import os

import pytest
from flask_jwt_extended import create_access_token

from backend import create_app, db


@pytest.fixture
def app():
    app = create_app(
        database_uri=os.environ.get(
            'TEST_DATABASE_URL',
            'postgresql://localhost:5432/piikki_test'
        )
    )
    app.debug = True

    yield app

    # Every test has its own app and connection pool. Without this the
    # database runs out of connections.
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def request_ctx(app):
    ctx = app.test_request_context()
    ctx.push()
    yield ctx
    ctx.pop()


@pytest.fixture
def logged_in_user():
    return


def _get_client(client, logged_in_user):
    original_open = client.open

    headers = {}

    if logged_in_user:
        headers['Authorization'] = 'JWT {}'.format(
            create_access_token(identity=logged_in_user)
        )

    def decorated_open(self, *args, **kwargs):
        if 'headers' in kwargs:
            headers.update(kwargs['headers'])
        kwargs['headers'] = headers

        return original_open(self, *args, **kwargs)

    client.open = decorated_open
    return client


@pytest.fixture
def client(app, logged_in_user):
    return _get_client(app.test_client(), logged_in_user)


@pytest.fixture
def database(app):
    db.session.remove()
    db.drop_all()
    db.create_all()
