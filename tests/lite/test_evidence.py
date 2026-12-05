import hashlib
import json
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from inspector_g.lite import evidence, graph
from inspector_g.lite.db import Database

CASE = "/api/cases/case"
EVIDENCE = CASE + "/evidence"


@pytest.fixture
def evidence_app(tmp_path):
    db = Database(tmp_path)
    with db.transaction() as conn:
        conn.executescript("""CREATE TABLE IF NOT EXISTS cases (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, scope TEXT NOT NULL,
            description TEXT NOT NULL, notes TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );""" + evidence.SCHEMA + graph.SCHEMA)
        conn.execute("INSERT INTO cases (id,name,scope,description,notes,created_at,updated_at) "
                     "VALUES ('case','Caso','people','','','2026','2026'),"
                     "('other','Otro','people','','','2026','2026')")
    app = FastAPI()
    app.include_router(evidence.router(db))
    app.include_router(graph.router(db))
    with TestClient(app) as client:
        yield client, db


def capture(client, **details):
    response = client.post(EVIDENCE, json={"description": "Página publicada", "url": "https://example.test/record", **details})
    assert response.status_code == 201, response.text
    return response.json()


def observe(db, event, *, tool="Motor 1", kind="profile", url="https://EXAMPLE.test:443/u?utm_source=x#bio", data=None):
    with db.transaction() as conn:
        return evidence.ingest(
            conn, case_id="case", scope="people", kind=kind, title="Ficha publicada",
            description="Referencia observada", url=url, tool_id=tool, tool_name=tool, tool_version="1.2",
            execution_id="ex-" + event, source=url, data=data or {}, original={"url": url}, event_id=event,
        )


def test_engines_group_unequivocal_profiles_not_independent_facts(evidence_app):
    client, db = evidence_app
    profile = observe(db, "first")
    assert observe(db, "first") == profile
    assert observe(db, "second", tool="Motor 2", url="https://example.test/u#bio") == profile
    assert observe(db, "third", url="https://example.test/u#posts") != profile
    assert observe(db, "address", kind="location", data={"location": "Barcelona"}) != profile
    assert observe(db, "address-other", kind="location", data={"location": "Madrid"}) != profile
    row = client.get(f"{EVIDENCE}/{profile}").json()
    assert row["state"] == "pending"
    assert row["tool_count"] == row["observation_count"] == 2
    assert row["source_count"] == 1
    assert [o["tool_version"] for o in row["observations"]] == ["1.2", "1.2"]
    assert row["observations"][0]["original"] == {"url": "https://EXAMPLE.test:443/u?utm_source=x#bio"}
    assert [r["id"] for r in client.get(EVIDENCE, params={"q": "motor 2", "kind": "profile"}).json()] == [profile]
    assert client.get(f"/api/cases/other/evidence/{profile}").status_code == 404
    assert client.get(f"{EVIDENCE}/{profile}", params={"scope": "companies"}).status_code == 404


def test_one_case_can_have_independent_evidence_in_both_scopes(evidence_app):
    client, _ = evidence_app
    own = capture(client)
    other = client.post(EVIDENCE, params={"scope": "companies"}, json={"description": "Empresa", "source": "Acta"})
    assert other.status_code == 201, other.text
    assert [row["id"] for row in client.get(EVIDENCE, params={"scope": "companies"}).json()] == [other.json()["id"]]
    assert [row["id"] for row in client.get(EVIDENCE).json()] == [own["id"]]


def test_manual_capture_state_changes_and_material_edits(evidence_app):
    client, _ = evidence_app
    assert client.post(EVIDENCE, json={"description": "Entrevista"}).status_code == 422
    row = capture(client, url=None, source="Acta de reunión", description="Reunión documentada", event_id="manual-1")
    assert capture(client, url=None, source="Acta de reunión", event_id="manual-1")["id"] == row["id"]
    path = f"{EVIDENCE}/{row['id']}"
    assert client.post(path + "/state", json={"state": "validated"}).status_code == 422
    validated = client.post(path + "/state", json={"state": "validated", "method": "documental"}).json()
    assert validated["validated_at"] and validated["confidence"] is None
    assert client.patch(path, json={"description": "Reunion documentada."}).json()["state"] == "validated"
    edited = client.patch(path, json={"source": "Entrevista telefónica"}).json()
    assert edited["state"] == "pending" and edited["validated_at"] is None
    assert edited["revision"] > validated["revision"]
    assert [(change["previous_state"], change["state"]) for change in edited["validation_history"]] == [
        ("pending", "validated"), ("validated", "pending"),
    ]
    assert client.post(path + "/state", json={"state": "discarded"}).json()["state"] == "discarded"
    assert client.get(EVIDENCE).json() == []
    assert client.get(EVIDENCE, params={"state": "discarded"}).json()[0]["id"] == row["id"]
    assert client.post(path + "/state", json={"state": "pending"}).json()["observation_count"] == 1


def test_identical_observations_keep_validation_and_discard_survives_new_results(evidence_app):
    client, db = evidence_app
    profile = observe(db, "base")
    path = f"{EVIDENCE}/{profile}"
    assert client.post(path + "/state", json={"state": "validated", "method": "manual"}).status_code == 200
    assert observe(db, "repeat", tool="Motor 2") == profile
    assert client.get(path).json()["state"] == "validated"
    assert observe(db, "conflict", data={"conflict": True}) == profile
    changed = client.get(path).json()
    assert changed["state"] == "pending" and changed["notice"]
    client.post(path + "/state", json={"state": "discarded"})
    assert observe(db, "discarded-again") == profile
    discarded = client.get(path).json()
    assert discarded["state"] == "discarded" and discarded["notice"]


def test_attachments_remain_private_and_original_after_split(evidence_app):
    client, db = evidence_app
    payload = b"%PDF-1.7\nSynthetic document\n"
    form = {"payload": json.dumps({"description": "Documento", "url": "https://example.test/record"})}
    uploading = client.post(EVIDENCE, data=form, files={"files": ("letter.pdf", payload, "text/html")})
    assert uploading.status_code == 201, uploading.text
    source = uploading.json()
    dest = capture(client, title="Otra ficha")
    candidates = client.get(f"{EVIDENCE}/{dest['id']}").json()["suggestions"]
    assert [c["id"] for c in candidates] == [source["id"]]
    base = f"{EVIDENCE}/{dest['id']}"
    combined = client.post(base + "/merge", json={"source_ids": [source["id"]], "confirm": True})
    assert combined.status_code == 200, combined.text
    row = combined.json()
    assert row["state"] == "pending" and row["observation_count"] == 2
    assert {o["id"] for o in row["observations"]} == {source["observations"][0]["id"], dest["observations"][0]["id"]}
    assert client.get(f"{EVIDENCE}/{source['id']}").status_code == 404
    attachment = row["attachments"][0]
    assert attachment["media_type"] == "application/pdf"
    assert attachment["sha256"] == hashlib.sha256(payload).hexdigest()
    file = db.root / "attachments" / attachment["id"]
    assert file.read_bytes() == payload and file.stat().st_mode & 0o077 == 0
    separated = client.post(base + "/split", json={"observation_ids": [source["observations"][0]["id"]], "confirm": True})
    assert separated.status_code == 201, separated.text
    split = separated.json()
    assert split["attachments"][0]["id"] == attachment["id"]
    download = f"{EVIDENCE}/{split['id']}/attachments/{attachment['id']}"
    result = client.get(download)
    assert result.content == payload and result.headers["content-disposition"].startswith("attachment;")
    assert client.get(download.replace(split["id"], dest["id"])).status_code == 404
    file.write_bytes(b"corrupt")
    assert client.get(download).status_code == 409
    assert client.delete(f"{EVIDENCE}/{split['id']}").is_error
    assert client.delete(f"{EVIDENCE}/{split['id']}", params={"confirm": "true"}).status_code == 204
    assert not file.exists()


def test_unsafe_attachment_names_cannot_leave_files_or_evidence(evidence_app):
    client, db = evidence_app
    form = {"payload": json.dumps({"description": "Documento", "source": "Acta"})}
    response = client.post(EVIDENCE, data=form, files=[("files", ("ok.pdf", b"%PDF-1.7", "application/pdf")),
                                                       ("files", ("../escape.pdf", b"%PDF-1.7", "application/pdf"))])
    assert response.status_code == 422
    assert client.get(EVIDENCE).json() == []
    assert not list(Path(db.root).glob("attachments/*"))
