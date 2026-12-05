import base64
import json
import struct
import zlib
from html.parser import HTMLParser

import pytest
from starlette.testclient import TestClient


@pytest.fixture
def report_client(tmp_path):
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path / "report-data"), base_url="http://127.0.0.1:8765", headers={"X-Inspector-G": "1"}) as client:
        yield client


def png(pixel: bytes) -> bytes:
    """Make a real one-pixel RGB raster, independent of upload/print production code."""
    def chunk(name: bytes, data: bytes = b"") -> bytes:
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0" + pixel)) + chunk(b"IEND"))


PNG = png(b"\x00\x80\x00")
PRIVATE_PNG = png(b"\x80\x00\x00")


def checked(response):
    assert response.is_success, response.text
    return response.json()


def create_case(client, name="Acta del ensayo"):
    return checked(client.post("/api/cases", json={"name": name, "scope": "people"}))["id"]


def add_evidence(client, case_id, title, *, scope="people", **fields):
    return checked(client.post(f"/api/cases/{case_id}/evidence?scope={scope}", json={
        "title": title, "description": f"Documento de origen: {title}",
        "url": "https://example.org/" + title.replace(" ", "-"), **fields,
    }))


def state(client, case_id, item, value, **fields):
    return checked(client.post(f"/api/cases/{case_id}/evidence/{item}/state?scope=people",
                               json={"state": value, **fields}))


class ReportText(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.heading_level = False
        self.headings = []
        self.targets = set()
        self.ids = set()
        self.images = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.heading_level = tag == "h2"
        if tag == "a" and attrs.get("href", "").startswith("#"):
            self.targets.add(attrs["href"][1:])
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "img":
            self.images.append(attrs["src"])

    def handle_endtag(self, tag):
        if tag == "h2":
            self.heading_level = False

    def handle_data(self, data):
        if self.heading_level:
            self.headings.append(data)


def test_reports_use_case_scope_state_and_order_and_survive_source_deletion(report_client):
    client = report_client
    case_id = create_case(client)
    other = create_case(client, "Otro expediente")
    pending = add_evidence(client, case_id, "Pendiente visible", tool_id="catalog-A", tool_name="Índice A")
    verified = add_evidence(client, case_id, "Verificada visible", tool_id="catalog-A", tool_name="Índice A",
                            tool_version="2.3", source="Registro original")
    excluded = add_evidence(client, case_id, "Descartada excluida")
    add_evidence(client, other, "Caso ajeno")
    add_evidence(client, case_id, "Empresa ajena", scope="companies")
    state(client, case_id, verified["id"], "validated", method="documental")
    state(client, case_id, excluded["id"], "discarded")
    base = f"/api/cases/{case_id}/reports"

    first = checked(client.post(base, json={"scope": "people", "title": "Entrega A"}))
    second = checked(client.post(base, json={"scope": "people", "title": "Entrega B"}))
    assert first["selection"]["evidence_ids"] == [pending["id"], verified["id"]]
    assert second["selection"] == first["selection"] and first["id"] != second["id"]
    first_url, second_url = (f"{base}/{row['id']}" for row in (first, second))
    printed = client.get(first_url + "/print")
    assert printed.is_success
    source = printed.text
    assert source.index("Pendiente visible") < source.index("Verificada visible")
    for value in ("Pendiente", "Validada", "Hipótesis", "Hecho", "Comprobación documental", "Índice A", "2.3", "Registro original"):
        assert value in source
    for value in ("Descartada excluida", "Caso ajeno", "Empresa ajena"):
        assert value not in source
    document = ReportText(source)
    assert document.headings == ["01 / Resumen ejecutivo", "02 / Alcance", "03 / Evidencias y fuentes",
                                 "04 / Validación y metodología", "05 / Conclusiones y limitaciones"]
    assert len(document.targets) == 5 and document.targets <= document.ids
    assert first["tools"][0]["active_evidence"] == 2
    assert first["tools"][0]["validated_evidence"] == 1

    changed_selection = {"block": "evidence", "selection": {"evidence_ids": [verified["id"], excluded["id"]]}}
    candidate = checked(client.post(second_url + "/preview", json=changed_selection))
    checked(client.post(second_url + "/regenerate", json={**changed_selection, "token": candidate["token"]}))
    second_print = client.get(second_url + "/print").text
    assert "Pendiente visible" not in second_print
    assert "Descartada excluida" in second_print and "Descartada · no válida" in second_print
    assert client.get(first_url + "/print").text == source
    assert client.get(f"/api/cases/{other}/reports/{first['id']}/print").status_code == 404

    assert client.delete(f"/api/cases/{case_id}/evidence/{verified['id']}?scope=people&confirm=true").is_success
    assert checked(client.get(first_url))["stale"][0]["status"] == "missing"
    assert client.get(first_url + "/print").text == source
    assert client.delete(first_url).status_code >= 400
    assert client.delete(first_url + "?confirm=true").is_success
    assert client.get(first_url).status_code == 404
    assert "Verificada visible" in client.get(second_url + "/print").text
    assert client.get(f"/api/cases/{case_id}/evidence/{pending['id']}?scope=people").is_success


def test_regeneration_preview_omits_fields_and_images_and_preserves_manual_text(report_client):
    client = report_client
    case_id = create_case(client)
    evidence_url = f"/api/cases/{case_id}/evidence"
    attachment_fields = {"url": "https://example.org/public?ref=URL_OMITIDA", "title": "Fotografía pública",
                         "description": "CAMPO PRIVADO", "source": "Archivo municipal"}

    evidence = checked(client.post(evidence_url + "?scope=people", data={"payload": json.dumps(attachment_fields)},
                                   files=[("files", ("permitida.png", PNG, "image/png")),
                                          ("files", ("omitida.png", PRIVATE_PNG, "image/png"))]))
    by_name = {item["name"]: item["id"] for item in evidence["attachments"]}
    report = checked(client.post(f"/api/cases/{case_id}/reports", json={"scope": "people", "title": "Entrega sensible"}))
    assert ReportText(client.get(f"/api/cases/{case_id}/reports/{report['id']}/print").text).images == []
    base = f"/api/cases/{case_id}/reports/{report['id']}"
    sections = {key: f"Anotación manual {index}" for index, key in enumerate(
        ("summary", "scope", "evidence", "validation", "conclusions"), 1)}
    checked(client.patch(base, json={"sections": sections}))
    selection = {"evidence_ids": [evidence["id"]], "omit_fields": {evidence["id"]: ["description"]},
                 "include_attachments": [by_name["permitida.png"]]}
    selection_change = {"block": "evidence", "selection": selection}
    preview = checked(client.post(base + "/preview", json=selection_change))
    assert "CAMPO PRIVADO" in client.get(base + "/print").text, "preview must not change saved content"
    assert client.post(base + "/regenerate", json=selection_change).status_code >= 400
    saved = checked(client.post(base + "/regenerate", json={**selection_change, "token": preview["token"]}))
    assert saved["sections"] == sections
    document = client.get(base + "/print").text
    assert document == preview["html"]
    assert "permitida.png" in document
    for forbidden in ("CAMPO PRIVADO", "URL_OMITIDA", "omitida.png"):
        assert forbidden not in document
    parsed = ReportText(document)
    assert [base64.b64decode(src.partition(",")[2]) for src in parsed.images] == [PNG]
    for text in sections.values():
        assert text in document
    original = client.get(f"{evidence_url}/{evidence['id']}/attachments/{by_name['omitida.png']}?scope=people")
    assert original.content == PRIVATE_PNG
    assert checked(client.get(f"{evidence_url}/{evidence['id']}?scope=people"))["description"] == "CAMPO PRIVADO"

    # A change in the source invalidates an impact preview instead of applying unseen content.
    older = checked(client.post(base + "/preview", json={"block": "evidence"}))
    state(client, case_id, evidence["id"], "validated", method="contraste")
    assert client.post(base + "/regenerate", json={"block": "evidence", "token": older["token"]}).status_code == 409
    assert checked(client.get(base))["stale"][0]["status"] == "changed"
    assert client.get(base + "/print").text == document
    latest = checked(client.post(base + "/preview", json={"block": "evidence"}))
    checked(client.post(base + "/regenerate", json={"block": "evidence", "token": latest["token"]}))
    refreshed = client.get(base + "/print").text
    assert "Contraste de fuentes" in refreshed
    assert "CAMPO PRIVADO" not in refreshed and "omitida.png" not in refreshed
    assert all(text in refreshed for text in sections.values())

    assert client.delete(f"{evidence_url}/{evidence['id']}?scope=people&confirm=true").is_success
    assert client.get(base + "/print").text == refreshed, "selected image is retained in the report snapshot"


def test_global_cutoff_does_not_change_case_statistics_or_saved_reports(report_client):
    client = report_client
    case_id = create_case(client)
    announcement = add_evidence(client, case_id, "Anuncio", tool_id="z", tool_name="Zeta")
    add_evidence(client, case_id, "Contrato", tool_id="z", tool_name="Zeta")
    duplicate = add_evidence(client, case_id, "Anuncio segundo registro", tool_id="z", tool_name="Zeta", tool_version="2")
    checked(client.post(f"/api/cases/{case_id}/evidence/{announcement['id']}/merge?scope=people",
                        json={"source_ids": [duplicate["id"]], "confirm": True}))
    validated = add_evidence(client, case_id, "Escritura", tool_id="a", tool_name="Alfa")
    state(client, case_id, validated["id"], "validated", method="documental")
    discarded = add_evidence(client, case_id, "Sin contribución", tool_id="z", tool_name="Zeta")
    state(client, case_id, discarded["id"], "discarded")
    add_evidence(client, case_id, "Dato empresarial", scope="companies", tool_id="a-co", tool_name="Alfa")
    reports = f"/api/cases/{case_id}/reports"
    first = checked(client.post(reports, json={"scope": "people", "title": "Primero"}))
    checked(client.post(reports, json={"scope": "people", "title": "Segundo"}))
    before = checked(client.get("/api/statistics?scope=people"))
    assert [(x["tool_id"], x["active_evidence"], x["validated_evidence"], x["reports"], x["executions"])
            for x in before["tools"]] == [("a", 1, 1, 2, 0), ("z", 2, 0, 2, 0)]
    company_stats = checked(client.get("/api/statistics?scope=companies"))
    assert [x["tool_id"] for x in company_stats["tools"]] == ["a-co"]
    saved_print = client.get(f"{reports}/{first['id']}/print").text
    assert client.post("/api/statistics/reset", json={"confirm": False}).status_code >= 400
    cutoff = checked(client.post("/api/statistics/reset", json={"confirm": True}))["cutoff"]
    assert checked(client.get("/api/statistics?scope=people")) == {"cutoff": cutoff, "tools": []}
    assert checked(client.get(f"/api/statistics?scope=people&case_id={case_id}")) == before
    assert client.get(f"{reports}/{first['id']}/print").text == saved_print
    assert checked(client.get(f"{reports}/{first['id']}"))["tools"] == first["tools"]
    new_association = add_evidence(client, case_id, "Nueva asociación", tool_id="z", tool_name="Zeta")
    checked(client.post(f"/api/cases/{case_id}/evidence/{announcement['id']}/merge?scope=people",
                        json={"source_ids": [new_association["id"]], "confirm": True}))
    after = checked(client.get("/api/statistics?scope=people"))
    assert [(x["tool_id"], x["active_evidence"], x["reports"]) for x in after["tools"]] == [("z", 1, 0)]


def test_statistics_count_started_internal_history_not_queued_requests(report_client, tmp_path):
    from inspector_g.lite.db import Database, new_id, now

    client = report_client
    case_id = create_case(client)
    other_id = create_case(client, "Historia ajena")
    db = Database(tmp_path / "report-data")
    with db.transaction() as conn:
        at = now()
        # Set up already-recorded internal history without launching a motor or contacting a target.
        conn.executemany(
            "INSERT INTO execution (id,case_id,scope,tool_id,tool_name,tool_version,kind,input,params,state,"
            "created_at,started_at,ended_at,error,adapter_id,request_id,request_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,'historical',lower(hex(randomblob(16))),'x')",
            ((new_id(), context, scope, "historical", "Herramienta retirada", "1.5", "username", "prueba", "{}",
              state, at, started, ended, None)
             for context, scope, state, started, ended in [
                 (case_id, "people", "completed", at, at),
                 (case_id, "people", "cancelled", at, at),
                 (case_id, "people", "pending", None, None),
                 (case_id, "companies", "completed", at, at),
                 (other_id, "people", "completed", at, at),
             ]),
        )
    scoped = checked(client.get(f"/api/statistics?case_id={case_id}&scope=people"))
    assert scoped["tools"] == [{"scope": "people", "tool_id": "historical", "tool_name": "Herramienta retirada",
                                "tool_version": "1.5", "active_evidence": 0, "validated_evidence": 0,
                                "reports": 0, "executions": 2}]
    assert checked(client.get("/api/statistics?scope=people"))["tools"][0]["executions"] == 3
    checked(client.post("/api/statistics/reset", json={"confirm": True}))
    assert checked(client.get("/api/statistics?scope=people"))["tools"] == []
    assert checked(client.get(f"/api/statistics?case_id={case_id}&scope=people")) == scoped


def test_new_case_starts_with_an_editable_report_titled_like_the_case(tmp_path):
    from fastapi.testclient import TestClient
    from inspector_g.lite.app import create_app

    with TestClient(create_app(tmp_path / "data"), base_url="http://127.0.0.1:8765", headers={"X-Inspector-G": "1"}) as api:
        case = api.post("/api/cases", json={"name": "Expediente Delta", "scope": "companies"}).json()
        [report] = api.get(f"/api/cases/{case['id']}/reports?scope=companies").json()
        assert report["title"] == "Expediente Delta"
        detail = api.get(f"/api/cases/{case['id']}/reports/{report['id']}").json()
        assert set(detail["sections"]) == {"summary", "scope", "evidence", "validation", "conclusions"}
        assert "Expediente Delta" in detail["sections"]["summary"] and "Hipótesis" in detail["sections"]["conclusions"]
        assert api.get(f"/api/cases/{case['id']}/reports?scope=people").json() == []
