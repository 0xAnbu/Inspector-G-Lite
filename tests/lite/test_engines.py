import hashlib
from pathlib import Path
from threading import Event, Thread
from time import monotonic, sleep
import os
import socket

import pytest
from fastapi.testclient import TestClient

from inspector_g.lite.db import REPO_ROOT
from inspector_g.lite.sandbox import PYTHON, Sandbox

HOST = 'http://127.0.0.1:8765'
HEADERS = {'Origin': HOST, 'X-Inspector-G': '1'}


def _status(api, case, job):
    until = monotonic() + 10
    while monotonic() < until:
        row = next(item for item in api.get(f'/api/cases/{case}/executions').json() if item['id'] == job)
        if row['state'] not in ('running', 'pending'):
            return row
        sleep(.025)
    raise AssertionError('La ejecución no terminó.')


def test_offline_engines_persist_positive_negative_and_idempotent_runs(tmp_path):
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path, knowledge_dir=REPO_ROOT / 'catalog'), base_url=HOST) as api:
        rows = {r['id']: r for r in api.get('/api/engines').json()['engines']}
        missing = [key for key in ('exiftool', 'phonenumbers', 'phoneinfoga') if not rows[key]['available']]
        if missing:
            pytest.skip('Requiere instalación de los motores locales fijados: ' + ', '.join(missing))
        assert rows['exiftool']['version'] == '13.64'
        assert rows['phoneinfoga']['version'] == '2.11.0'
        assert rows['phonenumbers']['version'] == '9.0.45'
        assert not any(rows[key]['available'] for key in ('maltego',))
        case = api.post('/api/cases', headers=HEADERS, json={'name':'Autorizado de prueba','scope':'people'}).json()['id']
        url = f'/api/cases/{case}/executions'
        phones = {'scope':'companies','kind':'phone','value':'+12025550123',
                  'tool_ids':['phonenumbers','phoneinfoga'],'request_id':'a'*32}
        assert api.post(url, headers=HEADERS, json={**phones, 'tool_ids':['maltego']}).status_code == 422
        response = api.post(url, headers=HEADERS, json=phones)
        assert response.status_code == 202, response.json()
        runs = response.json()
        assert {r['id'] for r in api.post(url, headers=HEADERS, json=phones).json()} == {r['id'] for r in runs}
        for run in runs:
            result = _status(api, case, run['id'])
            assert result['state'] == 'completed' and result['scope'] == 'companies', result
        negative = api.post(url, headers=HEADERS, json={**phones,'value':'+99912345678', 'request_id':'b'*32}).json()
        for run in negative:
            assert _status(api, case, run['id'])['state'] == 'no_results'
        photo = REPO_ROOT / 'tests/fixtures/exif-sample.jpg'
        expected = hashlib.sha256(photo.read_bytes()).hexdigest()
        with photo.open('rb') as original:
            artifact = api.post(f'/api/cases/{case}/execution-input', headers=HEADERS,
                                files={'file':('fixture.jpg',original,'image/jpeg')}).json()
        assert artifact['sha256'] == expected
        file_run = api.post(url, headers=HEADERS, json={'scope':'people','kind':'image', 'value':artifact['id'],'tool_ids':['exiftool'],'request_id':'c'*32}).json()[0]
        assert _status(api, case, file_run['id'])['state'] == 'completed'
        with api.app.state.db.transaction() as conn:
            persisted = conn.execute('SELECT e.scope,e.state,o.tool_name,o.tool_version,o.execution_id,o.data '
                                     'FROM evidence e JOIN observation o ON o.evidence_id=e.id ORDER BY o.tool_name').fetchall()
        assert [(r['scope'],r['state'],r['tool_name']) for r in persisted] == [
            ('people','pending','ExifTool'),('companies','pending','PhoneInfoga'),('companies','pending','Phonenumbers')]
        assert {r['execution_id'] for r in persisted} == {file_run['id'], *(r['id'] for r in runs)}
        assert expected in persisted[0]['data']
        with api.app.state.db.transaction() as conn:
            phone = conn.execute("SELECT id, description FROM evidence WHERE scope='companies'").fetchall()
        # AC-10: two engines, same number → one evidence with two observations.
        assert len(phone) == 1 and 'País de numeración' in phone[0]['description']
        assert hashlib.sha256(photo.read_bytes()).hexdigest() == expected


def test_sandbox_blocks_private_files_and_host_network_kills_detached_child(tmp_path):
    sandbox = Sandbox(tmp_path)
    if sandbox.error:
        pytest.skip(sandbox.error)
    sentinel = tmp_path / 'case-private'
    sentinel.write_text('archivo señuelo')
    cancel = Event()
    marker = 'ig-proof-'+os.urandom(8).hex()
    check = '''import os,socket,subprocess,sys,time
from pathlib import Path
assert not Path(sys.argv[1]).exists()
assert os.readlink('/proc/self/ns/net') != sys.argv[2]
with socket.socket() as test:
    test.settimeout(1)
    assert test.connect_ex(('127.0.0.1', int(sys.argv[3]))) != 0
subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)',sys.argv[4]], start_new_session=True)
print('capture stdout',flush=True)
print('capture stderr',file=sys.stderr,flush=True)
time.sleep(60)
'''
    def processes():
        for path in Path('/proc').glob('[0-9]*/cmdline'):
            try:
                args = path.read_bytes().split(b'\0')
            except OSError:
                continue
            if args[1:4] == [b'-c', b'import time; time.sleep(60)', marker.encode()]:
                yield path.parent.name
    with socket.socket() as listener:
        listener.bind(('127.0.0.1',0)); listener.listen()
        result = []
        thread = Thread(target=lambda: result.append(sandbox.run([str(PYTHON),'-I','-c',check,str(sentinel),
                            os.readlink('/proc/self/ns/net'),str(listener.getsockname()[1]),marker],cancel=cancel,timeout=8)))
        thread.start()
        try:
            deadline = monotonic()+4
            while monotonic()<deadline and not list(processes()):
                sleep(.02)
            assert list(processes()), 'No se observó el descendiente separado.'
        finally:
            cancel.set()
            thread.join(10)
        assert result[0].state == 'cancelled'
        assert b'capture stdout' in result[0].out and b'capture stderr' in result[0].err
        assert not list(processes())


@pytest.mark.network
def test_network_engines_real_public_test_identifiers_group_profiles(tmp_path):
    """N4: official test username `blue` (Sherlock's own data.json) and IANA example.com."""
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path, knowledge_dir=REPO_ROOT / 'catalog'), base_url=HOST) as api:
        rows = {r['id']: r for r in api.get('/api/engines').json()['engines']}
        if not all(rows[key]['available'] for key in ('sherlock', 'maigret', 'spiderfoot')):
            pytest.skip('Motores de red no instalados')
        case = api.post('/api/cases', headers=HEADERS, json={'name': 'N4', 'scope': 'people'}).json()['id']
        url = f'/api/cases/{case}/executions'
        runs = api.post(url, headers=HEADERS, json={'scope': 'people', 'kind': 'alias', 'value': 'blue',
                        'context': 'GitLab', 'tool_ids': ['sherlock', 'maigret', 'whatsmyname'],
                        'request_id': 'd' * 32}).json()
        domain = api.post(url, headers=HEADERS, json={'scope': 'companies', 'kind': 'domain', 'value': 'example.com', 'tool_ids': ['spiderfoot'], 'request_id': 'e' * 32}).json()
        for run in runs + domain:
            assert _status_long(api, case, run['id'])['state'] == 'completed'
        with api.app.state.db.transaction() as conn:
            github = conn.execute("SELECT e.id, count(o.id) n FROM evidence e JOIN observation o ON o.evidence_id=e.id "
                                  "WHERE e.canonical_url LIKE '%gitlab.com/blue' GROUP BY e.id").fetchall()
            resolved = conn.execute("SELECT count(*) FROM evidence WHERE scope='companies' AND kind='dns'").fetchone()[0]
        # AC-10: Sherlock, Maigret and WhatsMyName agree on one profile → one evidence, three observations.
        assert [row['n'] for row in github] == [3]
        assert resolved >= 1


def _status_long(api, case, job):
    until = monotonic() + 240
    while monotonic() < until:
        row = next(item for item in api.get(f'/api/cases/{case}/executions').json() if item['id'] == job)
        if row['state'] not in ('running', 'pending'):
            return row
        sleep(.2)
    raise AssertionError('La ejecución no terminó.')


def test_credentials_are_private_validated_and_required_by_ghunt(tmp_path):
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path, knowledge_dir=REPO_ROOT / 'catalog'), base_url=HOST) as api:
        secret = 'clave-sintetica-123'
        saved = api.put('/api/credentials/h8mail', headers=HEADERS, json={'values': {'hibp': secret}})
        assert saved.status_code == 200 and saved.json()['h8mail']['hibp'] is True
        assert secret not in api.get('/api/credentials').text
        stored = tmp_path / 'credentials' / 'h8mail.json'
        assert stored.stat().st_mode & 0o777 == 0o600 and (tmp_path / 'credentials').stat().st_mode & 0o777 == 0o700
        assert api.put('/api/credentials/h8mail', headers=HEADERS, json={'values': {'shell': 'x'}}).status_code == 422
        assert api.put('/api/credentials/h8mail', headers=HEADERS, json={'values': {'hibp': 'a\nb'}}).status_code == 422
        assert api.put('/api/credentials/h8mail', headers=HEADERS, json={'values': {'hibp': None}}).json()['h8mail']['hibp'] is False
        case = api.post('/api/cases', headers=HEADERS, json={'name': 'Credenciales', 'scope': 'people'}).json()['id']
        missing = api.post(f'/api/cases/{case}/executions', headers=HEADERS, json={
            'scope': 'people', 'kind': 'email', 'value': 'prueba@example.com',
            'tool_ids': ['ghunt'], 'request_id': 'f' * 32})
        rows = {r['id']: r for r in api.get('/api/engines').json()['engines']}
        if rows['ghunt']['available']:
            assert missing.status_code == 409 and 'GHunt' in missing.json()['detail']


@pytest.mark.network
def test_account_engines_real_runs_keep_no_secrets(tmp_path):
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path, knowledge_dir=REPO_ROOT / 'catalog'), base_url=HOST) as api:
        rows = {r['id']: r for r in api.get('/api/engines').json()['engines']}
        if not all(rows[key]['available'] for key in ('holehe', 'h8mail', 'ignorant')):
            pytest.skip('Motores de cuentas no instalados')
        case = api.post('/api/cases', headers=HEADERS, json={'name': 'N4 cuentas', 'scope': 'people'}).json()['id']
        url = f'/api/cases/{case}/executions'
        runs = api.post(url, headers=HEADERS, json={'scope': 'people', 'kind': 'email', 'value': 'test@gmail.com', 'tool_ids': ['holehe', 'h8mail', 'leaks'], 'request_id': '1' * 32}).json()
        runs += api.post(url, headers=HEADERS, json={'scope': 'people', 'kind': 'phone', 'value': '+12025550123', 'tool_ids': ['ignorant'], 'request_id': '2' * 32}).json()
        states = {run['adapter_id'] if 'adapter_id' in run else run['tool_name']: _status_long(api, case, run['id'])['state']
                  for run in runs}
        assert set(states.values()) <= {'completed', 'no_results'}, (states, api.get(url).json())
        with api.app.state.db.transaction() as conn:
            stored = ' '.join(str(tuple(row)) for row in conn.execute('SELECT * FROM observation'))
        assert 'PASS' not in stored and 'HASH' not in stored


def test_default_phone_region_and_starting_datum_reach_the_evidence(tmp_path):
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path, knowledge_dir=REPO_ROOT / 'catalog'), base_url=HOST) as api:
        if not {r['id']: r for r in api.get('/api/engines').json()['engines']}['phonenumbers']['available']:
            pytest.skip('Requiere Phonenumbers instalado')
        assert api.put('/api/preferences', headers=HEADERS, json={'maigret_top_sites': 10, 'wmn_nsfw': False,
                                                                  'phone_region': 'ES'}).status_code == 422
        assert api.put('/api/preferences', headers=HEADERS, json={'maigret_top_sites': 500, 'wmn_nsfw': False,
                                                                  'phone_region': 'ES'}).status_code == 200
        case = api.post('/api/cases', headers=HEADERS, json={'name': 'Región', 'scope': 'people'}).json()['id']
        # No "+" and no region typed: the default country from Configuración is used.
        run = api.post(f'/api/cases/{case}/executions', headers=HEADERS, json={
            'scope': 'people', 'kind': 'phone', 'value': '612345678', 'tool_ids': ['phonenumbers'],
            'request_id': '3' * 32}).json()[0]
        assert _status(api, case, run['id'])['state'] == 'completed'
        evidence = api.get(f'/api/cases/{case}/evidence').json()[0]
        detail = api.get(f'/api/cases/{case}/evidence/{evidence["id"]}').json()
        assert detail['observations'][0]['data']['metadata']['e164'] == '+34612345678'
        assert detail['observations'][0]['data']['query'] == {'kind': 'phone', 'value': '612345678'}


def test_search_engine_challenge_stops_web_search_without_retrying(tmp_path, monkeypatch):
    from inspector_g.lite import engines
    from inspector_g.lite.app import create_app
    from inspector_g.lite.sandbox import Result

    calls = []

    def blocked(engine, *args, **kwargs):
        calls.append(engine)
        return Result(b'{"state": "blocked", "results": []}', b'', 'exited', 0)

    with TestClient(create_app(tmp_path, knowledge_dir=REPO_ROOT / 'catalog'), base_url=HOST) as api:
        if not {r['id']: r for r in api.get('/api/engines').json()['engines']}['websearch']['available']:
            pytest.skip('Requiere el aislamiento de motores')
        monkeypatch.setattr(engines, 'run', blocked)
        case = api.post('/api/cases', headers=HEADERS, json={'name': 'Captcha', 'scope': 'people'}).json()['id']
        url = f'/api/cases/{case}/executions'
        job = api.post(url, headers=HEADERS, json={'scope': 'people', 'kind': 'alias', 'value': 'blue',
                                                    'tool_ids': ['websearch'], 'request_id': '4' * 32}).json()[0]
        row = _status(api, case, job['id'])
        assert row['state'] == 'failed' and 'captcha' in row['error']
        assert api.get(f'/api/cases/{case}/evidence').json() == []
        engine = {r['id']: r for r in api.get('/api/engines').json()['engines']}['websearch']
        assert not engine['available'] and 'captcha' in engine['reason']
        again = api.post(url, headers=HEADERS, json={'scope': 'people', 'kind': 'alias', 'value': 'blue',
                                                      'tool_ids': ['websearch'], 'request_id': '5' * 32})
        assert again.status_code == 409 and calls == ['websearch']
