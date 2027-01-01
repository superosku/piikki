from functools import wraps

from flask import abort
from flask_jwt_extended import current_user


def team_view(f):
    @wraps(f)
    def decorated_function(team_slug, *args, **kwargs):
        from backend import Team
        team = Team.query.filter_by(slug=team_slug).first_or_404()
        if team not in [
            membership.team for membership in current_user.memberships
        ]:
            abort(404)
        return f(team, *args, **kwargs)
    return decorated_function


def team_admin_required(f):
    @wraps(f)
    def decorated_function(team, *args, **kwargs):
        from backend import TeamMembership
        membership = TeamMembership.query.filter_by(
            team=team,
            user=current_user
        ).one()
        if not membership.is_admin:
            abort(403)
        return f(team, *args, **kwargs)
    return decorated_function
