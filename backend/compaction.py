import datetime

import click
from flask.cli import with_appcontext
from sqlalchemy import delete, func, insert, select

from backend.clock import utcnow
from backend.models import TabItem, Team, db

YEARS_TO_KEEP = 2
COMPACTED_NAME = 'Older entries'


class BalanceChangedError(Exception):
    pass


def get_cutoff(now):
    # Always the first day of a month, so that running this often doesn't
    # reveal single entries through small changes in the combined sums.
    return datetime.datetime(now.year - YEARS_TO_KEEP, now.month, 1)


def _get_balances(connection):
    rows = connection.execute(
        select(TabItem.person_id, func.sum(TabItem.price * TabItem.amount))
        .group_by(TabItem.person_id)
    )
    return {person_id: balance for person_id, balance in rows}


def compact_old_entries(cutoff, apply=False):
    """Combine the entries before the cutoff into one entry for each person.

    The combined entry is dated at the cutoff, so a later run with a newer
    cutoff merges it with the entries that have become old since.

    Everything is rolled back unless apply is True. Returns a list of
    (team slug, old entry count, combined entry count).
    """
    # Repeatable read keeps entries that are added during the run from
    # looking like changed balances.
    engine = db.engine.execution_options(isolation_level='REPEATABLE READ')
    with engine.connect() as connection, connection.begin() as transaction:
        balances = _get_balances(connection)

        is_old = TabItem.added_at < cutoff
        sums = connection.execute(
            select(
                TabItem.team_id,
                TabItem.person_id,
                func.sum(TabItem.price * TabItem.amount).label('price')
            )
            .where(is_old)
            .group_by(TabItem.team_id, TabItem.person_id)
            .order_by(TabItem.person_id)
        ).all()
        report = [
            tuple(row) for row in connection.execute(
                select(
                    Team.slug,
                    func.count(),
                    func.count(TabItem.person_id.distinct())
                )
                .join(TabItem, TabItem.team_id == Team.id)
                .where(is_old)
                .group_by(Team.slug)
                .order_by(Team.slug)
            )
        ]

        if sums:
            connection.execute(delete(TabItem).where(is_old))
            connection.execute(insert(TabItem), [
                {
                    'name': COMPACTED_NAME,
                    'price': row.price,
                    'amount': 1,
                    'added_at': cutoff,
                    'team_id': row.team_id,
                    'person_id': row.person_id,
                    'adder_id': None
                }
                for row in sums
            ])

        if _get_balances(connection) != balances:
            raise BalanceChangedError('Balances changed, nothing was saved.')

        if not apply:
            transaction.rollback()

    return report


@click.command('compact-old-entries')
@click.option(
    '--apply', is_flag=True,
    help='Save the changes. Without this nothing is changed.'
)
@with_appcontext
def compact_old_entries_command(apply):
    """Combine over 2 years old entries into one for each person.

    This can't be undone.
    """
    cutoff = get_cutoff(utcnow())
    click.echo('Database: {}'.format(db.engine.url.render_as_string()))
    click.echo('Combining entries before {:%Y-%m-%d}'.format(cutoff))

    report = compact_old_entries(cutoff, apply=apply)
    for slug, old_count, new_count in report:
        click.echo('{}: {} -> {}'.format(slug, old_count, new_count))
    click.echo('Total: {} -> {}'.format(
        sum(row[1] for row in report),
        sum(row[2] for row in report)
    ))

    if apply:
        click.echo('Saved.')
    else:
        click.echo('Dry run, nothing was changed. Use --apply to save.')
