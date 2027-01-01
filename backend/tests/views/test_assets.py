import pytest


@pytest.mark.usefixtures('request_ctx')
class TestAssets:
    def test_serves_built_files(self, app, client, monkeypatch, tmp_path):
        assets = tmp_path / 'build' / 'assets'
        assets.mkdir(parents=True)
        (tmp_path / 'build' / 'index.html').write_text('<title>Tabs</title>')
        (assets / 'index-123.js').write_text('run()')
        (tmp_path / 'backend').mkdir()
        monkeypatch.setattr(app, 'root_path', str(tmp_path / 'backend'))

        response = client.get('/')
        assert response.status_code == 200
        assert response.mimetype == 'text/html'
        assert response.get_data(as_text=True) == '<title>Tabs</title>'

        response = client.get('/assets/index-123.js')
        assert response.status_code == 200
        assert response.get_data(as_text=True) == 'run()'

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
