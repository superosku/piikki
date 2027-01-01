from flask import Blueprint, send_from_directory

assets = Blueprint('assets', __name__)

# Vite builds the frontend here. The path is relative to the backend folder.
BUILD_DIR = '../build'


@assets.route('/')
def index():
    return send_from_directory(BUILD_DIR, 'index.html')


@assets.route('/<path:path>')
def asset(path):
    return send_from_directory(BUILD_DIR, path)
