from flask import jsonify
from flask_jwt_extended import JWTManager

from backend.models import User, db

jwt = JWTManager()


def authenticate(username, password):
    if not isinstance(username, str) or not isinstance(password, str):
        return None
    user = User.query.filter_by(
        email=username.lower(),
        is_invite=False
    ).one_or_none()
    if user and user.check_password(password):
        return user


def unauthorized(error, description):
    return jsonify({
        'status_code': 401,
        'error': error,
        'description': description,
    }), 401


@jwt.user_identity_loader
def get_identity(user):
    return user.id


@jwt.user_lookup_loader
def get_user(header, payload):
    user_id = payload['identity']
    if 'exp' not in payload or not isinstance(user_id, int):
        return None
    return db.session.get(User, user_id)


@jwt.unauthorized_loader
def handle_missing_token(reason):
    return unauthorized('Authorization Required', reason)


@jwt.invalid_token_loader
def handle_invalid_token(reason):
    return unauthorized('Invalid token', reason)


@jwt.expired_token_loader
def handle_expired_token(header, payload):
    return unauthorized('Invalid token', 'Signature has expired')


@jwt.user_lookup_error_loader
def handle_missing_user(header, payload):
    return unauthorized('Invalid JWT', 'User does not exist')
