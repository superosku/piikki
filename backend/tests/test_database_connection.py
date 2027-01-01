import pytest
import sqlalchemy
from flask import url_for

from backend import create_app, db
from backend.tests.factories import UserFactory


@pytest.mark.usefixtures('request_ctx', 'database')
class TestDroppedDatabaseConnection:
    @pytest.fixture
    def logged_in_user(self):
        return UserFactory()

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


@pytest.mark.parametrize('scheme', ['postgres', 'postgresql'])
def test_supports_database_url_from_fly(scheme):
    app = create_app(database_uri=scheme + '://user:pass@host:5432/piikki')
    with app.app_context():
        assert db.engine.url.render_as_string(hide_password=False) == (
            'postgresql://user:pass@host:5432/piikki'
        )
