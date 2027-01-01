from flask import jsonify, request
from flask_jwt_extended import create_access_token

from backend.auth import authenticate, unauthorized
from backend.views.api import api


@api.route('/auth', methods=['POST'])
def login():
    data = request.get_json()
    if not isinstance(data, dict):
        data = {}

    user = authenticate(data.get('username'), data.get('password'))
    if not user:
        # The frontend depends on this description
        return unauthorized('Bad Request', 'Invalid credentials')

    return jsonify({'access_token': create_access_token(identity=user)})
