import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from inspector_g.lite.db import Database
from inspector_g.lite.knowledge import SCHEMA, router


API = "/api/knowledge"
CATALOG = {
    "schema_version": 1,
    "categories": [
        {"id": "people-example", "scope": "people", "name": "Referencia"},
        {"id": "companies-example", "scope": "companies", "name": "Referencia"},
    ],
    "entries": [
        {"id": "people-123", "scope": "people", "category_id": "people-example", "name": "Persona"},
        {"id": "companies-123", "scope": "companies", "category_id": "companies-example", "name": "Empresa"},
    ],
}
METHODOLOGY = {
    "schema_version": 1,
    "guidance": {"people": "Orientación personal", "companies": None},
    "routes": [{"id": "route", "scope": "people", "title": "Ubicación", "input_types": ["location"], "steps": [
        {"id": "first", "title": "Revisar", "actions": "Leer la fuente"},
        {"id": "second", "title": "Contrastar", "actions": "Leer otra fuente"},
    ]}],
}


def write(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def create_app(root, directory):
    root.mkdir(exist_ok=True)
    db = Database(root)
    with db.transaction() as conn:
        conn.executescript("""CREATE TABLE IF NOT EXISTS cases (
            id TEXT PRIMARY KEY, name TEXT, scope TEXT, description TEXT,
            notes TEXT, created_at TEXT, updated_at TEXT);
        """ + SCHEMA)
        conn.executemany("INSERT OR IGNORE INTO cases (id,name,scope) VALUES (?,?,?)", [
            ("one", "Caso uno", "people"), ("two", "Caso dos", "people"),
        ])
    app = FastAPI()
    app.include_router(router(db, directory))
    return TestClient(app)


@pytest.fixture
def knowledge(tmp_path):
    write(tmp_path / "tools.json", CATALOG)
    write(tmp_path / "methodology.json", METHODOLOGY)
    return create_app(tmp_path / "private", tmp_path), tmp_path


def test_catalog_keeps_last_valid_read_only_until_repaired(knowledge):
    client, directory = knowledge
    resource = directory / "tools.json"
    before = client.get(API + "/catalog").json()
    assert before["data"]["entries"][0]["name"] == "Persona"
    resource.write_text("<<<<<<< HEAD\n", encoding="utf-8")
    broken = client.get(API + "/catalog").json()
    assert broken["data"] == before["data"] and broken["error"]
    response = client.patch(API + "/catalog/people/entries/people-123", json={
        "revision": before["revision"], "changes": {"name": "No se guarda"},
    })
    assert response.status_code == 409
    assert resource.read_text() == "<<<<<<< HEAD\n"
    cold = create_app(directory / "private", directory).get(API + "/catalog").json()
    assert cold["data"] is None and cold["revision"] is None and cold["error"]
    write(resource, CATALOG)
    assert client.get(API + "/catalog").json() == before


def test_catalog_rejects_stale_and_concurrent_writes(knowledge):
    client, directory = knowledge
    path = API + "/catalog/people/entries/people-123"
    first = client.get(API + "/catalog").json()
    external = {**CATALOG, "entries": [{**CATALOG["entries"][0], "name": "Editada en disco"}, CATALOG["entries"][1]]}
    write(directory / "tools.json", external)
    assert client.patch(path, json={"revision": first["revision"], "changes": {"name": "Obsoleta"}}).status_code == 409
    current = client.get(API + "/catalog").json()
    assert current["data"]["entries"][0]["name"] == "Editada en disco"

    def edit(name):
        return client.patch(path, json={"revision": current["revision"], "changes": {"name": name}}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(edit, ["Primera", "Segunda"])) == [200, 409]
    result = json.loads((directory / "tools.json").read_bytes())["entries"]
    assert {row["id"]: row["name"] for row in result}["companies-123"] == "Empresa"
    assert next(row for row in result if row["id"] == "people-123")["name"] in {"Primera", "Segunda"}


def test_invalid_category_scope_and_unsafe_template_leave_catalog_unchanged(knowledge):
    client, _ = knowledge
    before = client.get(API + "/catalog").json()
    path = API + "/catalog/people/entries/people-123"
    for changes in [
        {"category_id": "companies-example"},
        {"url": "javascript:alert(1)"},
        {"template": {"input_type": "domain", "url": "https://{domain}.example.org/"}},
        {"template": {"input_type": "domain", "url": "https://example.org/#{domain}"}},
        {"status": "working"},
    ]:
        response = client.patch(path, json={"revision": before["revision"], "changes": changes})
        assert response.status_code == 422, response.json()
        assert client.get(API + "/catalog").json() == before


def test_catalog_import_previews_id_collisions_and_requires_explicit_actions(knowledge):
    client, _ = knowledge
    current = client.get(API + "/catalog").json()
    document = {**CATALOG, "entries": [{**CATALOG["entries"][0], "name": "Importada"}]}
    response = client.post(API + "/catalog/import/preview", json={"data": document})
    assert response.status_code == 200
    preview = response.json()
    assert [(row["id"], row["change"]) for row in preview["changes"]] == [
        ("companies-123", "delete"), ("people-123", "update"),
    ]
    payload = {"data": document, "revision": current["revision"], "preview": preview["preview"], "decisions": {}}
    assert client.post(API + "/catalog/import", json=payload).status_code == 422
    assert client.get(API + "/catalog").json() == current
    payload["decisions"] = {"entry:companies-123": "keep", "entry:people-123": "apply"}
    response = client.post(API + "/catalog/import", json=payload)
    assert response.status_code == 200, response.json()
    assert {row["id"]: row["name"] for row in response.json()["data"]["entries"]} == {
        "companies-123": "Empresa", "people-123": "Importada",
    }


def test_progress_survives_reordering_and_reopen_but_excludes_removed_steps(knowledge):
    client, directory = knowledge
    progress = API + "/progress/one/people"
    assert client.put(progress + "/route/first", json={"completed": True}).status_code == 200
    assert client.get(API + "/progress/two/people").json()["routes"][0]["completed"] == []
    assert client.get(API + "/progress/one/companies").json()["routes"] == []
    assert client.put(API + "/progress/one/companies/route/first", json={"completed": True}).status_code == 404

    doc = client.get(API + "/methodology").json()
    route = doc["data"]["routes"][0]
    route["steps"].reverse()
    route["steps"][1]["title"] = "Revisar detenidamente"
    response = client.put(API + "/methodology/people/routes/route", json={"revision": doc["revision"], "route": route})
    assert response.status_code == 200, response.json()
    client = create_app(directory / "private", directory)
    assert client.get(progress).json()["routes"][0]["completed"] == ["first"]
    assert client.put(progress + "/route/first", json={"completed": False}).json()["routes"][0]["completed"] == []
    assert client.put(progress + "/route/first", json={"completed": True}).status_code == 200
    doc = client.get(API + "/methodology").json()
    route = doc["data"]["routes"][0]
    route["steps"].pop()
    route["steps"].append({"title": "Nuevo", "actions": "Tomar nota"})
    response = client.put(API + "/methodology/people/routes/route", json={"revision": doc["revision"], "route": route})
    assert response.status_code == 200, response.json()
    assert client.get(progress).json()["routes"][0] == {"id": "route", "title": "Ubicación", "total": 2, "completed": []}
    assert client.put(progress + "/route/first", json={"completed": True}).status_code == 404


def test_reload_prunes_progress_for_steps_removed_outside_the_editor(knowledge):
    client, directory = knowledge
    progress = API + "/progress/one/people"
    assert client.put(progress + "/route/first", json={"completed": True}).status_code == 200
    modified = {**METHODOLOGY, "routes": [{**METHODOLOGY["routes"][0], "steps": METHODOLOGY["routes"][0]["steps"][1:]}]}
    write(directory / "methodology.json", modified)
    assert client.get(progress).json()["routes"][0]["total"] == 1
    write(directory / "methodology.json", METHODOLOGY)
    assert client.get(progress).json()["routes"][0]["completed"] == []


def test_mounted_catalog_contains_versioned_addition_and_both_location_routes():
    root = Path(__file__).resolve().parents[2]
    tools = json.loads((root / "catalog/tools.json").read_bytes())
    assert any(row["id"] == "people-999" and "Maigret" in row["name"] for row in tools["entries"])
    for adapter in ("exiftool", "phoneinfoga", "phonenumbers"):
        assert {row["scope"] for row in tools["entries"] if row["adapter_id"] == adapter
                and not row["hidden"] and row["status"] != "broken"} == {"people", "companies"}
    methodology = json.loads((root / "catalog/methodology.json").read_bytes())
    assert {row["scope"] for row in methodology["routes"] if "location" in row["input_types"]} == {"people", "companies"}


def test_write_failure_does_not_replace_catalog(knowledge, monkeypatch):
    from inspector_g.lite import knowledge_documents

    client, directory = knowledge
    before = client.get(API + "/catalog").json()
    exact_bytes = (directory / "tools.json").read_bytes()

    def deny_replace(_temporary, _target):
        raise PermissionError("test: atomic replace denied")

    monkeypatch.setattr(knowledge_documents, "replace", deny_replace)
    response = client.patch(API + "/catalog/people/entries/people-123", json={
        "revision": before["revision"], "changes": {"name": "No se guarda"},
    })
    assert response.status_code == 503
    assert (directory / "tools.json").read_bytes() == exact_bytes
    assert client.get(API + "/catalog").json() == before
    assert sorted(path.name for path in directory.glob(".tools.json.*")) == []


def test_scoped_category_reassignment_copy_and_bulk_preserve_other_attributes(knowledge):
    client, _ = knowledge
    catalog = API + "/catalog"
    initial = client.get(catalog).json()
    people = catalog + "/people"
    created = client.post(people + "/categories", json={"revision": initial["revision"], "name": "Nueva categoría"})
    assert created.status_code == 200
    snapshot = created.json()
    category = next(row["id"] for row in snapshot["data"]["categories"] if row["name"] == "Nueva categoría")
    edit = client.post(people + "/entries/bulk", json={
        "revision": snapshot["revision"], "ids": ["people-123"], "changes": {"favorite": True, "cost": "free"},
    })
    assert edit.status_code == 200
    snapshot = edit.json()
    original = next(row for row in snapshot["data"]["entries"] if row["id"] == "people-123")
    assert (original["name"], original["category_id"], original["favorite"], original["cost"]) == (
        "Persona", "people-example", True, "free",
    )
    occupied = people + "/categories/people-example"
    assert client.request("DELETE", occupied, json={"revision": snapshot["revision"], "confirm": True}).status_code == 422
    moved = client.request("DELETE", occupied, json={"revision": snapshot["revision"], "confirm": True, "reassign_to": category})
    assert moved.status_code == 200
    snapshot = moved.json()
    copied = client.post(people + "/entries/people-123/copy", json={
        "revision": snapshot["revision"], "category_id": "companies-example",
    })
    assert copied.status_code == 200
    rows = copied.json()["data"]["entries"]
    assert next(row for row in rows if row["id"] == "people-123")["category_id"] == category
    assert next(row for row in rows if row["id"] == "companies-123")["name"] == "Empresa"
    copy = next(row for row in rows if row["name"] == "Persona" and row["scope"] == "companies")
    assert copy["id"] not in {"people-123", "companies-123"}
    assert copy["category_id"] == "companies-example"
