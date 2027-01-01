"""
Checks the access rules of every API endpoint, based on the app's url map.

New endpoints are picked up automatically: they have to require a login, and
be closed from people outside the team, unless they are listed here.
"""
import pytest
from flask import url_for

from backend.tests.factories import (PersonFactory, TabItemFactory,
                                     TabTypeFactory, TeamFactory,
                                     TeamMembershipFactory, UserFactory)
from backend.tests.views.helpers import send_json

PUBLIC = {
    ('POST', '/auth'),
    ('POST', '/register'),
    ('GET', '/'),
    ('GET', '/<path:path>'),
}

ADMIN_ONLY = {
    ('POST', '/teams/<team_slug>/persons'),
    ('PUT', '/teams/<team_slug>/persons/<person_id>'),
    ('POST', '/teams/<team_slug>/tab-types'),
    ('DELETE', '/teams/<team_slug>/tab-types/<tab_type_id>'),
    ('POST', '/teams/<team_slug>/users/invite'),
    ('DELETE', '/teams/<team_slug>/users/<user_id>'),
}

MEMBERS = {
    ('GET', '/teams/<team_slug>/persons'),
    ('GET', '/teams/<team_slug>/tab-types'),
    ('GET', '/teams/<team_slug>/tab-items'),
    ('POST', '/teams/<team_slug>/tab-items'),
    ('DELETE', '/teams/<team_slug>/tab-items/<tab_item_id>'),
    ('GET', '/teams/<team_slug>/users'),
}

LOGGED_IN = {
    ('GET', '/teams'),
    ('POST', '/teams'),
    ('POST', '/change-password'),
}


def _get_endpoints(app):
    for rule in app.url_map.iter_rules():
        if rule.endpoint == 'static':
            continue
        path = rule.rule.replace('<int:', '<')
        for method in rule.methods - {'HEAD', 'OPTIONS'}:
            yield method, path


def _call(client, endpoint, ids):
    method, path = endpoint
    for name, value in ids.items():
        path = path.replace('<{}>'.format(name), str(value))
    assert '<' not in path
    return send_json(client, method, path, {})


@pytest.fixture
def team(request_ctx, database):
    return TeamFactory()


@pytest.fixture
def ids(team):
    user = UserFactory()
    TeamMembershipFactory(team=team, user=user)
    person = PersonFactory(team=team)
    return {
        'team_slug': team.slug,
        'user_id': user.id,
        'person_id': person.id,
        'tab_type_id': TabTypeFactory(team=team).id,
        'tab_item_id': TabItemFactory(
            team=team, person=person, adder=user
        ).id,
    }


def test_every_endpoint_is_listed(app):
    assert set(_get_endpoints(app)) == (
        PUBLIC | ADMIN_ONLY | MEMBERS | LOGGED_IN
    )


class TestWithoutToken:
    def test_returns_401(self, app, client, ids):
        for endpoint in set(_get_endpoints(app)) - PUBLIC:
            response = _call(client, endpoint, ids)
            assert response.status_code == 401, endpoint


class TestOutsideTheTeam:
    @pytest.fixture
    def logged_in_user(self, team):
        user = UserFactory()
        TeamMembershipFactory(team=TeamFactory(), user=user, is_admin=True)
        return user

    def test_returns_404(self, app, client, ids):
        for endpoint in set(_get_endpoints(app)) - PUBLIC - LOGGED_IN:
            response = _call(client, endpoint, ids)
            assert response.status_code == 404, endpoint


class TestNonAdminMember:
    @pytest.fixture
    def logged_in_user(self, team):
        user = UserFactory()
        TeamMembershipFactory(team=team, user=user, is_admin=False)
        return user

    def test_admin_endpoints_return_403(self, client, ids):
        for endpoint in ADMIN_ONLY:
            response = _call(client, endpoint, ids)
            assert response.status_code == 403, endpoint

    def test_member_endpoints_are_allowed(self, client, ids):
        for endpoint in MEMBERS:
            response = _call(client, endpoint, ids)
            assert response.status_code in (200, 400), endpoint

    def test_being_admin_elsewhere_does_not_help(
        self, client, logged_in_user, ids
    ):
        TeamMembershipFactory(
            team=TeamFactory(), user=logged_in_user, is_admin=True
        )
        for endpoint in ADMIN_ONLY:
            response = _call(client, endpoint, ids)
            assert response.status_code == 403, endpoint


class TestObjectsOfAnotherTeam:
    """Own team in the url, but the id belongs to another team."""

    @pytest.fixture
    def logged_in_user(self, team):
        user = UserFactory()
        TeamMembershipFactory(
            team=TeamFactory(slug='own'), user=user, is_admin=True
        )
        return user

    @pytest.mark.parametrize('method,endpoint,id_name,data', [
        ('PUT', 'modify_person', 'person_id', {'disabled': True}),
        ('DELETE', 'delete_tab_type', 'tab_type_id', {}),
        ('DELETE', 'tab_items_delete', 'tab_item_id', {}),
        ('DELETE', 'remove_user', 'user_id', {}),
    ])
    def test_returns_404(
        self, client, logged_in_user, ids, method, endpoint, id_name, data
    ):
        for object_id in (ids[id_name], 666):
            url = url_for(
                'api.' + endpoint, team_slug='own', **{id_name: object_id}
            )
            assert send_json(client, method, url, data).status_code == 404

    @pytest.mark.parametrize('method,path', [
        ('PUT', 'persons/abc'),
        ('DELETE', 'tab-types/abc'),
        ('DELETE', 'tab-items/abc'),
        ('DELETE', 'users/abc'),
    ])
    def test_returns_404_for_invalid_ids(
        self, client, logged_in_user, method, path
    ):
        response = send_json(
            client, method, '/teams/own/' + path, {'disabled': True}
        )
        # Urls that match no endpoint end up in the GET only asset route
        assert response.status_code in (404, 405)
