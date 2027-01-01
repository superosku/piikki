import pytest
from flask import url_for

from backend import User
from backend.tests.factories import UserFactory
from backend.tests.views.helpers import send_json


@pytest.mark.usefixtures('request_ctx', 'database')
class TestRegister:
    @pytest.fixture
    def data(self):
        return {
            'email': 'new@test.fi',
            'password': 'secret',
            'first_name': 'Pekka',
            'last_name': 'Puupää',
        }

    def _register(self, client, data):
        return send_json(client, 'POST', url_for('api.register'), data)

    def test_creates_user_that_can_log_in(self, client, data):
        response = self._register(client, data)
        assert response.status_code == 200
        user = User.query.one()
        assert user.email == 'new@test.fi'
        assert user.name == 'Pekka Puupää'
        assert user.is_invite is False
        assert user.memberships == []
        response = send_json(client, 'POST', '/auth', {
            'username': 'new@test.fi', 'password': 'secret'
        })
        assert response.status_code == 200

    def test_does_not_store_or_return_the_password(self, client, data):
        response = self._register(client, data)
        assert 'secret' not in response.get_data(as_text=True)
        assert 'secret' not in User.query.one().hash

    def test_saves_email_in_lower_case(self, client, data):
        data['email'] = 'New@Test.fi'
        assert self._register(client, data).status_code == 200
        assert User.query.one().email == 'new@test.fi'

    @pytest.mark.parametrize('email', ['new@test.fi', 'New@Test.fi'])
    def test_cant_take_over_existing_user(self, client, data, email):
        UserFactory(email='new@test.fi', password='original')
        data['email'] = email
        response = self._register(client, data)
        assert response.status_code == 400
        assert response.json == {'errors': {'email': 'Email already in use'}}
        assert User.query.one().check_password('original')

    @pytest.mark.parametrize('email', ['new@test.fi', 'New@Test.fi'])
    def test_completes_invited_user(self, client, data, email):
        user = UserFactory(email='new@test.fi', is_invite=True)
        data['email'] = email
        assert self._register(client, data).status_code == 200
        assert User.query.one() == user
        assert user.is_invite is False
        assert user.name == 'Pekka Puupää'
        assert user.check_password('secret')

    @pytest.mark.parametrize('field,value', [
        ('email', 'not-an-email'),
        ('email', ''),
        ('email', None),
        ('password', 'short'),
        ('password', None),
        ('first_name', 'ab'),
        ('last_name', 'ab'),
        ('last_name', 1),
        ('is_invite', True),
        ('id', 1),
    ])
    def test_validates_fields(self, client, data, field, value):
        data[field] = value
        response = self._register(client, data)
        assert response.status_code == 400
        assert list(response.json['errors']) == [field]
        assert User.query.count() == 0

    @pytest.mark.parametrize('field', [
        'email', 'password', 'first_name', 'last_name'
    ])
    def test_requires_all_fields(self, client, data, field):
        del data[field]
        response = self._register(client, data)
        assert response.status_code == 400
        assert list(response.json['errors']) == [field]
        assert User.query.count() == 0

    def test_returns_415_for_wrong_content_type(self, client):
        response = client.post(url_for('api.register'), data='email=a@b.fi')
        assert response.status_code == 415

    def test_returns_400_for_malformed_json(self, client):
        assert self._register(client, '{"email": ').status_code == 400
