"""Input validation of the endpoints that change data inside a team."""
import pytest

from backend import Person, TabItem, TabType, Team, TeamMembership, db
from backend.tests.factories import (PersonFactory, TabItemFactory,
                                     TabTypeFactory, TeamFactory,
                                     TeamMembershipFactory, UserFactory)
from backend.tests.views.helpers import send_json


@pytest.fixture
def team(request_ctx, database):
    return TeamFactory(slug='own')


@pytest.fixture
def is_admin():
    return True


@pytest.fixture
def logged_in_user(team, is_admin):
    user = UserFactory(email='own@test.fi')
    TeamMembershipFactory(team=team, user=user, is_admin=is_admin)
    return user


@pytest.fixture
def person(team):
    return PersonFactory(team=team)


class TestTabItems:
    URL = '/teams/own/tab-items'

    def _post(self, client, person, **kwargs):
        item = {'name': 'Beer', 'price': 2, 'amount': 1}
        item.update(kwargs)
        return send_json(client, 'POST', self.URL, {
            'tab_items': [item], 'person_id': person.id
        })

    @pytest.mark.parametrize('field,value', [
        ('price', 'abc'), ('price', None),
        ('price', 'nan'), ('price', float('nan')),
        ('price', 'inf'), ('price', float('inf')), ('price', '-inf'),
        ('price', 1e9),
        ('amount', 'abc'), ('amount', None),
        ('amount', 'nan'), ('amount', 'inf'), ('amount', 1e10),
        ('name', None), ('name', 1),
        ('adder_id', 1), ('added_at', '2020-01-01'),
    ])
    def test_rejects_invalid_values(self, client, person, field, value):
        response = self._post(client, person, **{field: value})
        assert response.status_code == 400
        assert TabItem.query.count() == 0

    def test_creates_many_items(self, client, person):
        response = send_json(client, 'POST', self.URL, {
            'tab_items': [
                {'name': 'Beer', 'price': 2, 'amount': 3},
                {'name': 'Cider', 'price': 1.5, 'amount': 2},
            ],
            'person_id': person.id
        })
        assert response.status_code == 201
        assert response.json['persons'][0]['total_depth'] == '9.00'
        assert [
            (item['name'], item['total'])
            for item in response.json['tab_types']
        ] == [('Beer', '6.00'), ('Cider', '3.00')]
        assert TabItem.query.count() == 2

    def test_one_invalid_item_rejects_all(self, client, person):
        response = send_json(client, 'POST', self.URL, {
            'tab_items': [
                {'name': 'Beer', 'price': 2, 'amount': 3},
                {'name': 'Cider', 'price': 'x', 'amount': 2},
            ],
            'person_id': person.id
        })
        assert response.status_code == 400
        assert TabItem.query.count() == 0

    @pytest.mark.parametrize('data', [
        {}, [], None, {'tab_items': []}, {'person_id': 1},
        {'tab_items': [], 'person_id': 'abc'},
    ])
    def test_rejects_malformed_body(self, client, team, data):
        response = send_json(client, 'POST', self.URL, data)
        assert response.status_code == 400

    def test_admin_can_add_negative_tabs(self, client, person):
        assert self._post(client, person, price=-5).status_code == 201
        assert TabItem.query.one().total == -5

    @pytest.mark.parametrize('page', ['-1', '1.5', '', '99999999999999999999'])
    def test_rejects_invalid_pages(self, client, team, page):
        response = client.get(self.URL + '?page=' + page)
        assert response.status_code == 400

    def test_search_is_limited_to_own_team(
        self, client, team, person, logged_in_user
    ):
        other = TeamFactory()
        TabItemFactory(team=team, person=person, adder=logged_in_user)
        TabItemFactory(
            team=other, person=PersonFactory(team=other),
            adder=logged_in_user
        )
        for search in ('Beer', 'Pekka', "' OR 1=1 --"):
            response = client.get(
                self.URL, query_string={'search': search}
            )
            assert response.status_code == 200
            expected = 0 if 'OR' in search else 1
            assert response.json['meta']['count'] == expected


class TestTabItemsAsNonAdmin(TestTabItems):
    @pytest.fixture
    def is_admin(self):
        return False

    def test_admin_can_add_negative_tabs(self, client, person):
        for values in ({'price': -5}, {'amount': -1}, {'price': '-0.01'}):
            assert self._post(client, person, **values).status_code == 400
        assert TabItem.query.count() == 0

    def test_can_add_tabs(self, client, person, logged_in_user):
        assert self._post(client, person).status_code == 201
        assert TabItem.query.one().adder == logged_in_user


class TestTabTypes:
    @pytest.mark.parametrize('field,value', [
        ('price', 0), ('price', -1), ('price', 'abc'), ('price', None),
        ('price', 'nan'), ('price', 'inf'), ('price', 100), ('price', 99.999),
        ('name', ''), ('name', 'x' * 21), ('name', 1), ('team_id', 1),
    ])
    def test_rejects_invalid_values(self, client, team, field, value):
        data = {'name': 'Beer', 'price': 2}
        data[field] = value
        response = send_json(client, 'POST', '/teams/own/tab-types', data)
        assert response.status_code == 400
        assert TabType.query.count() == 0

    def test_accepts_the_highest_price(self, client, team):
        response = send_json(
            client, 'POST', '/teams/own/tab-types',
            {'name': 'Whisky', 'price': 99.99}
        )
        assert response.status_code == 200
        assert response.json[0]['price'] == '99.99'

    def test_deleting_leaves_old_tab_items(
        self, client, team, person, logged_in_user
    ):
        tab_type = TabTypeFactory(team=team)
        TabItemFactory(team=team, person=person, adder=logged_in_user)
        response = client.delete(
            '/teams/own/tab-types/{}'.format(tab_type.id)
        )
        assert response.status_code == 200
        assert TabItem.query.count() == 1


class TestPersons:
    @pytest.mark.parametrize('data', [
        {}, [], {'name': 'x'}, {'name': 'x' * 21}, {'name': None},
        {'name': 'Pekka', 'team_id': 2},
    ])
    def test_rejects_invalid_person(self, client, team, data):
        response = send_json(client, 'POST', '/teams/own/persons', data)
        assert response.status_code == 400
        assert Person.query.count() == 0

    @pytest.mark.parametrize('data', [
        {}, {'disabled': 'yes'}, {'disabled': None},
        {'disabled': True, 'name': 'Other'},
    ])
    def test_rejects_invalid_edit(self, client, person, data):
        response = send_json(
            client, 'PUT', '/teams/own/persons/{}'.format(person.id), data
        )
        assert response.status_code == 400
        db.session.refresh(person)
        assert person.disabled is False

    def test_can_enable_again(self, client, person):
        for disabled in (True, False):
            response = send_json(
                client, 'PUT', '/teams/own/persons/{}'.format(person.id),
                {'disabled': disabled}
            )
            assert response.status_code == 200
            assert response.json[0]['disabled'] is disabled


class TestTeams:
    @pytest.mark.parametrize('data', [
        {}, [], {'name': 'x'}, {'name': 'x' * 16}, {'name': 1},
        {'name': 'Club', 'slug': 'own'},
    ])
    def test_rejects_invalid_team(self, client, team, data):
        response = send_json(client, 'POST', '/teams', data)
        assert response.status_code == 400
        assert Team.query.count() == 1

    def test_creator_becomes_admin(self, client, team, logged_in_user):
        response = send_json(client, 'POST', '/teams', {'name': 'Club'})
        assert response.status_code == 201
        created = Team.query.filter_by(name='Club').one()
        membership = TeamMembership.query.filter_by(team=created).one()
        assert membership.user == logged_in_user
        assert membership.is_admin is True
        assert [
            row['is_admin'] for row in response.json
            if row['id'] == created.id
        ] == [True]


class TestUsers:
    URL = '/teams/own/users/invite'

    @pytest.mark.parametrize('data', [
        {}, [], {'email': 'new@test.fi'}, {'is_admin': False},
        {'email': 'not-an-email', 'is_admin': False},
        {'email': 'new@test.fi', 'is_admin': 'maybe'},
    ])
    def test_rejects_invalid_invite(self, client, team, data):
        UserFactory(email='new@test.fi')
        response = send_json(client, 'POST', self.URL, data)
        assert response.status_code == 400
        assert TeamMembership.query.count() == 1

    def test_returns_415_for_wrong_content_type(self, client, team):
        assert client.post(self.URL).status_code == 415

    def test_invite_email_is_case_insensitive(self, client, team):
        user = UserFactory(email='new@test.fi')
        response = send_json(client, 'POST', self.URL, {
            'email': 'New@Test.fi', 'is_admin': False
        })
        assert response.status_code == 201
        assert TeamMembership.query.filter_by(user=user).count() == 1

    def test_removing_keeps_the_user_and_other_teams(self, client, team):
        user = UserFactory()
        other = TeamFactory()
        TeamMembershipFactory(team=team, user=user)
        TeamMembershipFactory(team=other, user=user)
        response = client.delete('/teams/own/users/{}'.format(user.id))
        assert response.status_code == 200
        assert [membership.team for membership in (
            TeamMembership.query.filter_by(user=user)
        )] == [other]


class TestChangePassword:
    @pytest.mark.parametrize('data', [
        {}, [], {'current_password': 'secret'},
        {'new_password': 'supersecret'},
        {'current_password': 'secret', 'new_password': 'short'},
        {'current_password': 'secret', 'new_password': None},
        {'current_password': 'secret', 'new_password': 'longer', 'id': 2},
    ])
    def test_rejects_invalid_data(self, client, logged_in_user, data):
        response = send_json(client, 'POST', '/change-password', data)
        assert response.status_code == 400
        assert logged_in_user.check_password('secret')

    def test_returns_415_for_wrong_content_type(self, client, team):
        assert client.post('/change-password').status_code == 415

    def test_only_new_password_works_afterwards(self, client, team):
        response = send_json(client, 'POST', '/change-password', {
            'current_password': 'secret', 'new_password': 'supersecret'
        })
        assert response.status_code == 200
        assert [
            send_json(client, 'POST', '/auth', {
                'username': 'own@test.fi', 'password': password
            }).status_code for password in ('secret', 'supersecret')
        ] == [401, 200]
