from pathlib import Path

from fastapi.testclient import TestClient

from inspector_g.lite.app import create_app


URL = 'http://127.0.0.1:8765'
WRITE = {'X-Inspector-G': '1', 'Origin': URL}


def client(path: Path):
    return TestClient(create_app(path), base_url=URL)


def test_cases_are_private_independent_and_survive_restart(tmp_path):
    old = tmp_path / 'cases.db'
    old.write_bytes(b'old installation')
    data = tmp_path / 'lite'
    with client(data) as api:
        assert api.get('/api/cases').json() == {'cases': [], 'active_id': None}
        people = api.post('/api/cases', headers=WRITE, json={'name': 'Persona 1', 'scope': 'people'}).json()
        company = api.post('/api/cases', headers=WRITE, json={'name': 'Empresa 1', 'scope': 'companies'}).json()
        updated = api.patch(f'/api/cases/{people["id"]}', headers=WRITE,
                            json={'name': 'Revisado', 'notes': 'Nota privada de persona'}).json()
        assert updated['id'] == people['id'] and updated['created_at'] == people['created_at']
        assert updated['updated_at'] > people['updated_at']
        assert api.get(f'/api/cases/{company["id"]}').json()['notes'] == ''
    with client(data) as api:
        assert api.get('/api/cases').json()['active_id'] == company['id']
        assert api.get(f'/api/cases/{people["id"]}').json()['name'] == 'Revisado'
        assert api.delete(f'/api/cases/{company["id"]}', headers=WRITE).status_code == 422
        assert api.delete(f'/api/cases/{company["id"]}?confirm=true', headers=WRITE).status_code == 204
        assert api.get('/api/cases').json()['active_id'] == people['id']
    assert old.read_bytes() == b'old installation'
    assert (data.stat().st_mode & 0o777) == 0o700
    assert ((data / 'research.sqlite3').stat().st_mode & 0o777) == 0o600


def test_loopback_only_and_cross_site_writes_do_not_create_cases(tmp_path):
    with client(tmp_path / 'lite') as api:
        case = {'name': 'No guardar', 'scope': 'people'}
        assert api.get('/api/cases', headers={'Host': 'rebind.invalid:8765'}).status_code == 400
        assert api.get('/api/cases', headers={'Sec-Fetch-Site': 'cross-site'}).status_code == 403
        for headers in ({}, {'X-Inspector-G': '1', 'Origin': 'http://127.0.0.1:9000'},
                        {**WRITE, 'Origin': 'null'}, {**WRITE, 'Sec-Fetch-Site': 'cross-site'}):
            assert api.post('/api/cases', headers=headers, json=case).status_code == 403
        preflight = api.options('/api/cases', headers={'Origin': 'https://other.invalid',
                                'Access-Control-Request-Method': 'POST'})
        assert 'access-control-allow-origin' not in preflight.headers
        assert not api.get('/api/cases').json()['cases']
