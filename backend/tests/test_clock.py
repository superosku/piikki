import datetime
import time

import pytest

from backend.clock import utcnow


@pytest.fixture
def finnish_server(monkeypatch):
    monkeypatch.setenv('TZ', 'Europe/Helsinki')
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def test_utcnow_doesnt_depend_on_server_time_zone(finnish_server):
    expected = datetime.datetime.fromtimestamp(
        time.time(), datetime.timezone.utc
    ).replace(tzinfo=None)
    assert abs(utcnow() - expected) < datetime.timedelta(minutes=1)
