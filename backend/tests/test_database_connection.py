import pytest
import sqlalchemy
from flask import url_for

import backend
from backend import User, db
from backend.tests.factories import UserFactory


class Slept(Exception):
    pass


@pytest.mark.usefixtures('request_ctx', 'database')
class TestDroppedDatabaseConnection:
    @pytest.fixture
    def logged_in_user(self):
        return UserFactory()

    def test_waits_before_retrying(self, logged_in_user, monkeypatch):
        def sleep(seconds):
            raise Slept()

        def get(user_id):
            raise sqlalchemy.exc.OperationalError('SELECT 1', {}, None)

        monkeypatch.setattr(backend.time, 'sleep', sleep)
        monkeypatch.setattr(User, 'query', type('Query', (), {
            'get': staticmethod(get)
        }))
        with pytest.raises(Slept):
            backend.identity({'identity': 1})
