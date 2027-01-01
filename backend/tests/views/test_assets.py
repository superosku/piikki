import json

import pytest


@pytest.mark.usefixtures('request_ctx')
class TestAssets:
    def test_index_links_to_built_files(self, client, monkeypatch, tmpdir):
        tmpdir.mkdir('build').join('webpack_manifest.json').write(json.dumps({
            'status': 'built',
            'errors': None,
            'files': {
                'javascript': ['build/javascript-123.js'],
                'styles': ['build/styles-123.js', 'build/styles-123.css'],
            }
        }))
        monkeypatch.setattr('sys.path', [str(tmpdir)] + __import__('sys').path)
        response = client.get('/')
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert 'src="javascript-123.js"' in html
        assert 'href="styles-123.css"' in html

    @pytest.mark.parametrize('path', [
        '/missing.js',
        '/backend/models.py',
        '/../backend/models.py',
        '/..%2Fbackend%2Fmodels.py',
        '/%2e%2e/requirements.txt',
        '//etc/passwd',
        '/%2Fetc%2Fpasswd',
    ])
    def test_does_not_serve_other_files(self, client, path):
        response = client.get(path)
        assert response.status_code in (308, 301, 404)
        assert b'import' not in response.get_data()
        assert b'root:' not in response.get_data()


@pytest.mark.usefixtures('request_ctx')
class TestHttps:
    def test_redirects_http_to_https(self, app, client):
        app.debug = False
        response = client.get('/teams')
        assert response.status_code == 302
        assert response.headers['Location'] == 'https://localhost/teams'

    def test_does_not_redirect_behind_https_proxy(self, app, client):
        app.debug = False
        response = client.get('/teams', headers={'X-Forwarded-Proto': 'https'})
        assert response.status_code == 401
