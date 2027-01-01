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

    def test_request_succeeds_after_connection_is_dropped(
        self, app, client, logged_in_user
    ):
        db.session.commit()
        self._drop_connections(app)
        response = client.get(url_for('api.teams'))
        assert response.status_code == 200

    def _drop_connections(self, app):
        engine = sqlalchemy.create_engine(
            app.config['SQLALCHEMY_DATABASE_URI']
        )
        with engine.connect() as connection:
            connection.execute(sqlalchemy.text(
                'SELECT pg_terminate_backend(pid) FROM pg_stat_activity '
                'WHERE datname = current_database() '
                'AND pid <> pg_backend_pid()'
            )).fetchall()
        engine.dispose()
