import datetime


def utcnow():
    """Return the current time in UTC, without an offset.

    The database columns don't have a time zone, and everything in them is
    in UTC.
    """
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def format_utc(value):
    """Format a time from the database so that clients know it is in UTC."""
    return value.replace(tzinfo=datetime.timezone.utc).isoformat()
