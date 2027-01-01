import datetime
import os

import sqlalchemy
import voluptuous
from flask import Flask, current_app, jsonify, redirect, request
from flask_cors import CORS

from backend.auth import jwt
from backend.compaction import compact_old_entries_command
from backend.models import User
from backend.views import *


def _get_engine_uri(database_uri):
    # Fly and Heroku use the postgres:// scheme, which SQLAlchemy has dropped
    if database_uri and database_uri.startswith('postgres://'):
        return database_uri.replace('postgres://', 'postgresql://', 1)
    return database_uri


def _redirect_to_https():
    if (
        not current_app.debug and
        not request.is_secure and
        request.headers.get('X-Forwarded-Proto', 'http') != 'https'
    ):
        return redirect(request.url.replace('http://', 'https://', 1))


def create_app(
    database_uri=os.environ.get('DATABASE_URL')
):
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = _get_engine_uri(database_uri)
    # Fly closes idle database connections. Check that a connection still
    # works before using it, and reconnect if it doesn't.
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}

    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')

    # These keep tokens compatible with the ones Flask-JWT created, which are
    # valid for years. Changing them logs everybody out.
    app.config['JWT_IDENTITY_CLAIM'] = 'identity'
    app.config['JWT_HEADER_TYPE'] = 'JWT'
    app.config['JWT_ACCESS_TOKEN_EXPIRES'] = datetime.timedelta(hours=50000)
    app.config['JWT_DECODE_LEEWAY'] = 10

    jwt.init_app(app)

    CORS(app)
    app.before_request(_redirect_to_https)

    from backend.models import db
    db.init_app(app)

    from backend.views.api import api
    from backend.views.assets import assets
    app.register_blueprint(api)
    app.register_blueprint(assets)

    app.cli.add_command(compact_old_entries_command)

    @app.errorhandler(voluptuous.error.MultipleInvalid)
    def handler_voluptuous_error(multiple_invalid):
        # TODO: implement this properly
        d = {
            str(
                invalid.path[0] if len(invalid.path) > 0 else 'general'
            ): [invalid.msg]
            for invalid in multiple_invalid.errors
        }
        response = jsonify({'errors': d})
        response.status_code = 400
        return response

    @app.errorhandler(sqlalchemy.orm.exc.NoResultFound)
    def handle_sqlalchemy_no_result_found_error(error):
        # TODO: Hmm should something be done here?
        response = jsonify({
            'error': 'No results found'
        })
        response.status_code = 404
        return response

    return app
