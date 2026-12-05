import hashlib
import io
import json
import sqlite3
import zipfile

import pytest
from starlette.testclient import TestClient


H = {"X-Inspector-G": "1"}
ZIP = {**H, "Content-Type": "application/zip"}
CASE = "/api/portability/case"
RESTORE = "/api/portability/restore"
ORIGINAL = b"Documento autorizado de prueba.\n"


@pytest.fixture
def make_client(tmp_path):
    from inspector_g.lite.app import create_app

    def make(name):
        return TestClient(create_app(tmp_path / name), base_url="http://127.0.0.1:8765", headers=H)

    return make


def checked(response):
    assert response.is_success, response.text
    return response.json()


def case(client, name, scope="people"):
    return checked(client.post("/api/cases", json={"name": name, "scope": scope}))["id"]


def evidence(client, case_id, scope, label):
    endpoint = f"/api/cases/{case_id}/evidence?scope={scope}"
    return checked(client.post(endpoint, data={"payload": json.dumps({
        "title": label, "description": label, "source": "Archivo propio", "tool_id": "offline",
        "tool_name": "Fuente histórica", "tool_version": "2.1", "event_id": f"evento-{scope}",
    })}, files={"files": ("original.txt", ORIGINAL, "text/plain")}))


def review(client, endpoint, content):
    return checked(client.post(endpoint + "/preview", headers=ZIP, content=content))


def apply(client, endpoint, content, preview, **params):
    return client.post(endpoint + "/apply", params={"token": preview["token"], "confirm": "true", **params},
                       headers=ZIP, content=content)


def export(client, case_id):
    response = client.get(f"/api/cases/{case_id}/export")
    assert response.is_success, response.text
    return response.content


def test_round_trip_case_scopes_files_history_graph_report_and_copy(make_client):
    with make_client("source") as source, make_client("target") as target:
        origin = case(source, "Expediente portátil")
        prefix = f"/api/cases/{origin}"
        checked(source.patch(prefix, json={"notes": "Notas que viajan"}))
        person = evidence(source, origin, "people", "Persona de ejemplo")
        company = evidence(source, origin, "companies", "Empresa de ejemplo")
        unrelated = case(source, "Caso privado que no viaja", "companies")
        evidence(source, unrelated, "companies", "Registro privado")
        report = checked(source.post(prefix + "/reports", json={"scope": "people", "title": "Acta portátil"}))
        graph = checked(source.get(prefix + "/graph?scope=people"))
        evidence_node = next(node for node in graph["nodes"] if node["id"] == "e-" + person["id"])
        manual = checked(source.post(prefix + "/graph/nodes?scope=people", json={
            "kind": "person", "label": "Corrección local", "support_ids": [person["id"]],
        }))["id"]
        checked(source.post(prefix + "/graph/groups?scope=people", json={
            "label": "Grupo portable", "member_ids": [manual, evidence_node["id"]],
        }))
        selected = export(source, origin)
        preview = review(target, CASE, selected)
        assert preview["collision"] is None
        assert checked(apply(target, CASE, selected, preview))["case_id"] == origin
        assert [row["id"] for row in checked(target.get("/api/cases"))["cases"]] == [origin]
        assert checked(target.get(prefix))["notes"] == "Notas que viajan"
        for scope, item in (("people", person), ("companies", company)):
            detail = checked(target.get(f"{prefix}/evidence/{item['id']}?scope={scope}"))
            assert detail["observations"][0]["tool_name"] == "Fuente histórica"
            attachment = detail["attachments"][0]["id"]
            assert target.get(f"{prefix}/evidence/{item['id']}/attachments/{attachment}?scope={scope}").content == ORIGINAL
        assert checked(target.get(prefix + f"/reports/{report['id']}"))["selection"]["evidence_ids"] == [person["id"]]
        preview = review(target, CASE, selected)
        assert preview["collision"]["id"] == origin
        assert apply(target, CASE, selected, preview).status_code == 409
        copy_id = checked(apply(target, CASE, selected, preview, strategy="copy"))["case_id"]
        assert copy_id != origin
        copied = f"/api/cases/{copy_id}"
        [new_report] = [row for row in checked(target.get(copied + "/reports?scope=people")) if row["title"] == "Acta portátil"]
        assert new_report["id"] != report["id"]
        [new_evidence] = checked(target.get(copied + f"/reports/{new_report['id']}"))["selection"]["evidence_ids"]
        assert new_evidence != person["id"]
        graph = checked(target.get(copied + "/graph?scope=people"))
        group = next(node for node in graph["nodes"] if node["label"] == "Grupo portable")
        assert "e-" + new_evidence in group["member_ids"] and manual not in group["member_ids"]
        current = checked(source.patch(prefix, json={"notes": "Notas sustituidas"}))
        update = export(source, origin)
        assert apply(target, CASE, update, preview, strategy="replace").status_code == 409
        preview = review(target, CASE, update)
        assert checked(apply(target, CASE, update, preview, strategy="replace"))["case_id"] == origin
        assert checked(target.get(prefix))["notes"] == current["notes"]


def rewrite(content, change):
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(content)) as before, zipfile.ZipFile(output, "w") as after:
        change(before, after)
    return output.getvalue()


def mutate_records(content, mutate):
    def change(before, after):
        manifest = json.loads(before.read("manifest.json"))
        records = json.loads(before.read("case.json"))
        mutate(records)
        updated = json.dumps(records).encode()
        manifest["files"]["case.json"] = {"size": len(updated), "sha256": hashlib.sha256(updated).hexdigest()}
        for name in before.namelist():
            after.writestr(name, {"manifest.json": json.dumps(manifest), "case.json": updated}.get(name, before.read(name)))
    return rewrite(content, change)


@pytest.mark.parametrize("invalid", ["malformed", "duplicate", "symlink", "checksum", "cross-case", "duplicate-row"])
def test_invalid_case_archive_leaves_target_unchanged(make_client, invalid):
    with make_client("origin") as source, make_client("destination") as target:
        src = case(source, "Origen")
        keep = case(target, "Conservar")
        evidence(source, src, "companies", "Muestra")
        content = export(source, src)
        if invalid in {"cross-case", "duplicate-row"}:
            def changed(records):
                if invalid == "cross-case":
                    records["evidence"][0]["case_id"] = keep
                else:
                    records["evidence"].append(dict(records["evidence"][0]))
            content = mutate_records(content, changed)
        elif invalid == "malformed":
            content = content[:len(content) // 2]
        else:
            def changed(before, after):
                for name in before.namelist():
                    member = zipfile.ZipInfo(name)
                    data = before.read(name)
                    if name.startswith("attachments/"):
                        if invalid == "symlink":
                            member.create_system, member.external_attr = 3, 0o120777 << 16
                        elif invalid == "checksum":
                            data = b"x" + data[1:]
                    after.writestr(member, data)
                if invalid == "duplicate":
                    with pytest.warns(UserWarning):
                        after.writestr("manifest.json", before.read("manifest.json"))
            content = rewrite(content, changed)
        initial = checked(target.get("/api/cases"))
        assert target.post(CASE + "/preview", headers=ZIP, content=content).status_code == 422
        assert checked(target.get("/api/cases")) == initial


def test_backup_restore_files_collisions_blocking_and_rollback(make_client, monkeypatch):
    from inspector_g.lite import portability

    with make_client("backup-source") as source, make_client("backup-target") as target:
        saved = case(source, "Contenido de la copia")
        item = evidence(source, saved, "companies", "Original de empresa")
        old = case(target, "Contenido anterior")
        evidence(target, old, "people", "Original previo")
        db = target.app.state.db
        backup = source.get("/api/portability/backup")
        assert backup.is_success, backup.text
        content = backup.content
        preview = review(target, RESTORE, content)
        assert preview["current_cases"] == 1 and preview["cases"] == 1
        with db.transaction() as conn:
            conn.execute("""INSERT INTO execution (id,case_id,scope,tool_id,tool_name,tool_version,adapter_id,kind,input,
                           params,state,created_at,request_id,request_hash)
                           VALUES (?,?, 'people','offline','Prueba','1','offline','name','Muestra','{}','running',?, ?, ?)""",
                         ("1" * 32, old, "2025-01-01T00:00:00+00:00", "2" * 32, "3" * 64))
        assert target.get("/api/portability/backup").status_code == 409
        assert target.post(RESTORE + "/preview", headers=ZIP, content=content).status_code == 409
        assert apply(target, RESTORE, content, preview).status_code == 409
        assert target.delete(f"/api/cases/{old}?confirm=true").status_code == 409
        with db.transaction() as conn:
            conn.execute("DELETE FROM execution")
        before_files = {path.name: path.read_bytes() for path in (db.root / "attachments").iterdir()}
        replace = portability.os.replace

        def fail_publish(src, dst):
            if dst == db.path and src.name == "research.sqlite3":
                raise OSError("Fallo de publicación inducido")
            return replace(src, dst)

        with monkeypatch.context() as patch:
            patch.setattr(portability.os, "replace", fail_publish)
            assert apply(target, RESTORE, content, preview).status_code == 500
        assert checked(target.get(f"/api/cases/{old}"))["name"] == "Contenido anterior"
        assert {path.name: path.read_bytes() for path in (db.root / "attachments").iterdir()} == before_files
        assert apply(target, RESTORE, content, preview).is_success
        assert target.get(f"/api/cases/{old}").status_code == 404
        assert checked(target.get(f"/api/cases/{saved}"))["name"] == "Contenido de la copia"
        attachment = item["attachments"][0]["id"]
        endpoint = f"/api/cases/{saved}/evidence/{item['id']}/attachments/{attachment}?scope=companies"
        assert target.get(endpoint).content == ORIGINAL
        assert target.delete(f"/api/cases/{saved}?confirm=true").is_success
        assert not list((db.root / "attachments").iterdir())
        with sqlite3.connect(db.path) as conn:
            assert not conn.execute("PRAGMA foreign_key_check").fetchall()
