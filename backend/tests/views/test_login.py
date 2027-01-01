import base64
import datetime
import json

import jwt
import pytest
from flask import url_for

from backend import User, db
from backend.tests.factories import UserFactory
from backend.tests.views.helpers import send_json


def _login(client, username, password):
    return send_json(client, 'POST', '/auth', {
        'username': username, 'password': password
    })


def _get_teams(client, authorization):
    return client.get('/teams', headers={'Authorization': authorization})


@pytest.mark.usefixtures('request_ctx', 'database')
class TestLogin:
    @pytest.fixture
    def user(self):
        return UserFactory(email='pekka@test.fi', password='secret')

    def test_returns_a_working_token(self, client, user):
        response = _login(client, 'pekka@test.fi', 'secret')
        assert response.status_code == 200
        assert set(response.json) == {'access_token'}
        token = response.json['access_token']
        assert _get_teams(client, 'JWT ' + token).status_code == 200

    def test_email_is_case_insensitive(self, client, user):
        response = _login(client, 'Pekka@Test.fi', 'secret')
        assert response.status_code == 200

    @pytest.mark.parametrize('username,password', [
        ('pekka@test.fi', 'wrong'),
        ('pekka@test.fi', 'SECRET'),
        ('nobody@test.fi', 'secret'),
        ("' OR 1=1 --", 'secret'),
        ('pekka@test.fi', ''),
        ('', ''),
        ('pekka@test.fi', None),
    ])
    def test_rejects_invalid_credentials(
        self, client, user, username, password
    ):
        response = _login(client, username, password)
        assert response.status_code == 401
        # The frontend depends on this description
        assert response.json['description'] == 'Invalid credentials'
        assert 'access_token' not in response.json

    def test_rejects_users_that_have_not_registered(self, client):
        UserFactory(
            email='invited@test.fi', password='secret', is_invite=True
        )
        response = _login(client, 'invited@test.fi', 'secret')
        assert response.status_code == 401

    @pytest.mark.parametrize('data', [
        {}, [], 'not json', {'username': 'pekka@test.fi'},
        {'username': 1, 'password': 'secret'},
        {'username': 'pekka@test.fi', 'password': 1},
        {'username': {'a': 1}, 'password': ['secret']},
    ])
    def test_rejects_malformed_requests(self, client, user, data):
        response = send_json(client, 'POST', '/auth', data)
        assert response.status_code in (400, 401)


@pytest.mark.usefixtures('request_ctx', 'database')
class TestToken:
    @pytest.fixture
    def user(self):
        return UserFactory()

    @pytest.fixture
    def claims(self, user):
        now = datetime.datetime.now(datetime.timezone.utc)
        return {
            'identity': user.id,
            'iat': now,
            'nbf': now,
            'exp': now + datetime.timedelta(hours=1),
        }

    def _encode(self, app, claims, key=None, algorithm='HS256'):
        return jwt.encode(
            claims, key or app.config['SECRET_KEY'], algorithm=algorithm
        )

    def test_accepts_valid_token(self, app, client, claims):
        token = self._encode(app, claims)
        assert _get_teams(client, 'JWT ' + token).status_code == 200

    def test_identifies_the_right_user(self, app, client, claims):
        UserFactory()
        token = self._encode(app, claims)
        response = send_json(
            client, 'POST', url_for('api.change_password'),
            {'current_password': 'secret', 'new_password': 'supersecret'},
            headers={'Authorization': 'JWT ' + token}
        )
        assert response.status_code == 200
        db.session.expire_all()
        changed = [
            user.id for user in User.query
            if user.check_password('supersecret')
        ]
        assert changed == [claims['identity']]

    def test_login_lasts_for_years(self, app, client, claims):
        """People stay logged in, so a change here logs everybody out"""
        claims['iat'] -= datetime.timedelta(days=5 * 365)
        claims['nbf'] = claims['iat']
        token = self._encode(app, claims)
        assert _get_teams(client, 'JWT ' + token).status_code == 200

        UserFactory(email='long@test.fi')
        token = _login(client, 'long@test.fi', 'secret').json['access_token']
        body = token.split('.')[1]
        payload = json.loads(base64.urlsafe_b64decode(
            body + '=' * (-len(body) % 4)
        ).decode('utf-8'))
        assert payload['exp'] - payload['iat'] == 50000 * 60 * 60

    def test_rejects_expired_token(self, app, client, claims):
        claims['exp'] = claims['iat'] - datetime.timedelta(hours=1)
        token = self._encode(app, claims)
        assert _get_teams(client, 'JWT ' + token).status_code == 401

    def test_rejects_token_signed_with_another_key(self, app, client, claims):
        token = self._encode(app, claims, key='x' * 32)
        assert _get_teams(client, 'JWT ' + token).status_code == 401

    def test_rejects_unsigned_token(self, client, user):
        def encode(data):
            return base64.urlsafe_b64encode(
                json.dumps(data).encode('utf-8')
            ).decode('utf-8').rstrip('=')

        token = '{}.{}.'.format(
            encode({'alg': 'none', 'typ': 'JWT'}),
            encode({
                'identity': user.id, 'iat': 1, 'nbf': 1, 'exp': 9999999999
            })
        )
        assert _get_teams(client, 'JWT ' + token).status_code == 401

    def test_rejects_modified_token(self, app, client, claims):
        header, _, signature = self._encode(app, claims).split('.')
        claims['identity'] += 1
        UserFactory()
        payload = self._encode(app, claims).split('.')[1]
        token = '.'.join([header, payload, signature])
        assert _get_teams(client, 'JWT ' + token).status_code == 401

    def test_rejects_token_of_deleted_user(self, app, client, user, claims):
        token = self._encode(app, claims)
        db.session.delete(user)
        db.session.commit()
        assert _get_teams(client, 'JWT ' + token).status_code == 401

    @pytest.mark.parametrize('claim', ['exp', 'identity'])
    def test_rejects_token_with_missing_claims(
        self, app, client, claims, claim
    ):
        del claims[claim]
        token = self._encode(app, claims)
        assert _get_teams(client, 'JWT ' + token).status_code == 401

    @pytest.mark.parametrize('authorization', [
        'JWT', 'JWT undefined', 'JWT a.b.c', 'JWT a b', 'Bearer abc', 'abc',
    ])
    def test_rejects_malformed_headers(self, client, user, authorization):
        assert _get_teams(client, authorization).status_code == 401


@pytest.mark.usefixtures('request_ctx', 'database')
class TestLoginsFromBeforeTheUpgrade:
    """Made with Python 3.5, Flask-JWT 0.3.2, PyJWT 1.4.2, passlib 1.7.1"""
    TOKEN = (
        'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJuYmYiOjE3OTg3OTQ2NDE'
        'sImlkZW50aXR5IjoxLCJpYXQiOjE3OTg3OTQ2NDEsImV4cCI6NDk1MjM5NDY'
        '0MX0.nB4yavT_8gbRLn6OdVX21dB6AJ___ZMSK2qFwOPPVVM'
    )
    PASSWORD_HASH = (
        '$pbkdf2-sha256$29000$ydkb45wTQmhN6b03JqT0Pg$TX8CvT'
        'EOWL3c.c.8sK6aekWX2apiVNThCYL6Yw5Kh1c'
    )

    def test_old_token_still_works(self, app, client):
        app.config['SECRET_KEY'] = 'legacy-key'
        assert UserFactory().id == 1
        assert _get_teams(client, 'JWT ' + self.TOKEN).status_code == 200

    def test_old_password_still_works(self, client):
        user = UserFactory(email='old@test.fi')
        user.hash = self.PASSWORD_HASH
        db.session.commit()
        for password, status_code in (
            ('legacy-password', 200), ('wrong', 401)
        ):
            response = _login(client, 'old@test.fi', password)
            assert response.status_code == status_code
