import datetime
from decimal import Decimal

import pytest
from flask import url_for

from backend import TabItem, compaction
from backend.compaction import compact_old_entries, get_cutoff
from backend.tests.factories import (PersonFactory, TabItemFactory,
                                     TeamFactory, TeamMembershipFactory,
                                     UserFactory)

CUTOFF = datetime.datetime(2024, 5, 1)
OLD = datetime.datetime(2023, 3, 4, 12, 30)


def _get_items():
    return [
        (item.person_id, item.name, item.total, item.added_at, item.adder_id)
        for item in TabItem.query.order_by(TabItem.person_id, TabItem.added_at)
    ]


@pytest.mark.parametrize('now, cutoff', [
    (datetime.datetime(2026, 5, 31, 23, 59), datetime.datetime(2024, 5, 1)),
    (datetime.datetime(2028, 2, 29), datetime.datetime(2026, 2, 1)),
])
def test_cutoff_is_start_of_month_two_years_ago(now, cutoff):
    assert get_cutoff(now) == cutoff


@pytest.mark.usefixtures('request_ctx', 'database')
class TestCompactOldEntries:
    @pytest.fixture
    def user(self):
        return UserFactory()

    @pytest.fixture
    def team(self, user):
        team = TeamFactory(slug='mine')
        TeamMembershipFactory(team=team, user=user)
        return team

    @pytest.fixture
    def add_item(self, user):
        def add(person, **kwargs):
            return TabItemFactory(
                person=person, team=person.team, adder=user, **kwargs
            )
        return add

    def test_combines_old_entries_of_each_person(self, team, user, add_item):
        person1 = PersonFactory(team=team)
        person2 = PersonFactory(team=TeamFactory(slug='other'))
        add_item(person1, price=Decimal('2.50'), amount=3, added_at=OLD)
        add_item(person1, price=Decimal('-5.10'), added_at=OLD)
        add_item(person1, name='New', price=4, added_at=CUTOFF)
        add_item(person2, price=7, added_at=OLD)
        id1, id2, user_id = person1.id, person2.id, user.id

        report = compact_old_entries(CUTOFF, apply=True)

        assert report == [('mine', 2, 1), ('other', 1, 1)]
        items = _get_items()
        assert sorted(items, key=str) == sorted([
            (id1, 'Older entries', Decimal('2.40'), CUTOFF, None),
            (id1, 'New', Decimal('4.00'), CUTOFF, user_id),
            (id2, 'Older entries', Decimal('7.00'), CUTOFF, None),
        ], key=str)

    def test_dry_run_changes_nothing(self, team, add_item):
        person = PersonFactory(team=team)
        add_item(person, added_at=OLD)
        add_item(person, added_at=OLD)
        before = _get_items()

        assert compact_old_entries(CUTOFF) == [('mine', 2, 1)]
        assert _get_items() == before

    def test_same_cutoff_again_changes_nothing(self, team, add_item):
        add_item(PersonFactory(team=team), added_at=OLD)
        compact_old_entries(CUTOFF, apply=True)
        before = _get_items()

        assert compact_old_entries(CUTOFF, apply=True) == []
        assert _get_items() == before

    def test_later_run_merges_earlier_combined_entry(self, team, add_item):
        person = PersonFactory(team=team)
        add_item(person, price=3, added_at=OLD)
        add_item(person, price=4, added_at=datetime.datetime(2024, 5, 20))
        person_id = person.id
        compact_old_entries(CUTOFF, apply=True)

        later = datetime.datetime(2024, 6, 1)
        compact_old_entries(later, apply=True)

        assert _get_items() == [
            (person_id, 'Older entries', Decimal('7.00'), later, None)
        ]

    def test_saves_nothing_if_balances_change(
        self, team, add_item, monkeypatch
    ):
        add_item(PersonFactory(team=team), added_at=OLD)
        before = _get_items()
        balances = iter([{1: 1}, {1: 2}])
        monkeypatch.setattr(
            compaction, '_get_balances', lambda connection: next(balances)
        )

        with pytest.raises(compaction.BalanceChangedError):
            compact_old_entries(CUTOFF, apply=True)
        assert _get_items() == before

    def test_command_saves_only_with_apply(self, app, team, add_item):
        person = PersonFactory(team=team)
        add_item(person, added_at=OLD)
        add_item(person, added_at=OLD)
        runner = app.test_cli_runner()

        result = runner.invoke(args=['compact-old-entries'])
        assert result.exit_code == 0, result.output
        assert 'mine: 2 -> 1' in result.output
        assert 'nothing was changed' in result.output
        assert TabItem.query.count() == 2

        result = runner.invoke(args=['compact-old-entries', '--apply'])
        assert result.exit_code == 0, result.output
        assert 'Saved.' in result.output
        assert TabItem.query.count() == 1


@pytest.mark.usefixtures('request_ctx', 'database')
class TestCombinedEntryInLog:
    @pytest.fixture
    def logged_in_user(self):
        return UserFactory()

    def test_has_no_adder(self, client, logged_in_user):
        team = TeamFactory(slug='mine')
        TeamMembershipFactory(team=team, user=logged_in_user)
        TabItemFactory(
            team=team, person=PersonFactory(team=team),
            adder=logged_in_user, added_at=OLD
        )
        compact_old_entries(CUTOFF, apply=True)

        response = client.get(url_for('api.tab_items', team_slug='mine'))

        assert response.status_code == 200
        item, = response.json['data']
        assert item['name'] == 'Older entries'
        assert item['adder'] is None
        assert item['can_be_deleted'] is False
