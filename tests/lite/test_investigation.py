import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from inspector_g.lite import cases, evidence, graph, investigation
from inspector_g.lite.db import Database
from inspector_g.lite.knowledge import Knowledge


@pytest.fixture
def api(tmp_path):
    db = Database(tmp_path / 'data')
    db.initialize(evidence.SCHEMA, graph.SCHEMA)
    directory = tmp_path / 'catalog'
    directory.mkdir()
    category = {'id': 'lookup', 'scope': 'people', 'name': 'Referencias'}
    company_category = {'id': 'legal', 'scope': 'companies', 'name': 'Registros'}
    base = {'scope': 'people', 'category_id': 'lookup', 'input_types': ['alias'],
            'url': 'https://example.org/', 'cost': 'free'}
    favorite = {**base, 'id': 'favorite', 'name': 'Zeta', 'favorite': True,
                'template': {'input_type': 'alias', 'url': 'https://example.org/?q={alias}'}}
    tool = {**base, 'id': 'verified', 'name': 'Beta', 'status': 'working', 'cost': 'paid',
            'verified_on': '2026-01-01', 'verification_kind': 'documented', 'verification_note': 'Ficha local'}
    rows = [favorite, tool, {**base, 'id': 'free', 'name': 'Alfa'},
            {**base, 'id': 'hidden', 'name': 'Oculta', 'hidden': True},
            {**base, 'id': 'broken', 'name': 'No funciona', 'status': 'broken'},
            {**base, 'id': 'wrong-type', 'name': 'Correo', 'input_types': ['email']},
            {**base, 'id': 'other-scope', 'scope': 'companies', 'category_id': 'legal', 'name': 'Empresas'}]
    (directory / 'tools.json').write_text(json.dumps({'schema_version': 1, 'categories': [category, company_category],
                                                      'entries': rows}), encoding='utf-8')
    app = FastAPI()
    app.include_router(cases.router(db, lambda _: pytest.fail('Unexpected deletion')))
    app.include_router(evidence.router(db))
    app.include_router(investigation.router(db, Knowledge(directory)))
    with TestClient(app) as client:
        yield client


def test_dashboard_agrees_with_active_evidence_and_excludes_other_cases_and_scopes(api):
    case_id = api.post('/api/cases', json={'name': 'Muestra', 'scope': 'people'}).json()['id']
    other = api.post('/api/cases', json={'name': 'Independiente', 'scope': 'people'}).json()['id']
    path = f'/api/cases/{case_id}/evidence'

    def add(title, *, base=path, scope='people', tool=None):
        response = api.post(base, params={'scope': scope}, json={'title': title, 'description': 'Registro propio',
                                                                  'source': 'Documento propio', 'tool_name': tool})
        assert response.status_code == 201
        return response.json()['id']

    validated = add('Validada')
    pending = add('Pendiente', tool='Herramienta A')
    discarded = add('Descartada')
    related = add('Otro registro del mismo hecho', tool='Herramienta B')
    merged = api.post(f'{path}/{pending}/merge', json={'source_ids': [related], 'confirm': True})
    assert merged.status_code == 200
    add('Otro ámbito', scope='companies')
    add('Otro expediente', base=f'/api/cases/{other}/evidence')
    for identifier, payload in ((validated, {'state': 'validated', 'method': 'manual'}),
                                (discarded, {'state': 'discarded'})):
        assert api.post(f'{path}/{identifier}/state', json=payload).status_code == 200

    dashboard = api.get(f'/api/cases/{case_id}/investigation', params={'scope': 'people'}).json()
    assert dashboard['counts'] == {'active': 2, 'observations': 3, 'validated': 1, 'pending': 1}
    assert [(row['id'], row['observation_count'], row['tool_count']) for row in dashboard['groups']] == [
        (pending, 2, 2), (validated, 1, 0),
    ]
    assert [row['id'] for row in dashboard['recent']] == [pending, validated]
    assert api.get(f'/api/cases/{case_id}/investigation?scope=companies').json()['counts']['active'] == 1
    assert api.get('/api/cases/nonexistent/investigation?scope=people').status_code == 404


def test_recommendations_filter_sort_and_expose_only_local_preview_metadata(api):
    response = api.get('/api/investigation/recommendations', params={'scope': 'people', 'kind': 'alias'})
    assert response.status_code == 200
    assert [row['id'] for row in response.json()['entries']] == ['favorite', 'verified', 'free']
    response = api.get('/api/investigation/recommendations', params={'scope': 'people', 'kind': 'alias', 'category': 'legal'})
    assert response.json()['entries'] == []
    favorite = api.get('/api/investigation/recommendations?scope=people&kind=alias',
                       follow_redirects=False).json()['entries'][0]
    assert favorite['template'] == {'input_type': 'alias', 'url': 'https://example.org/?q={alias}'}
    assert api.get('/api/investigation/recommendations?scope=companies&kind=alias').status_code == 422
