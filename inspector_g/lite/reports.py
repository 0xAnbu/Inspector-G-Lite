"""Independent draft snapshots and portable HTML reports; no motor or PDF generation."""

import base64
import hashlib
import json
import os
from collections.abc import Sequence
from contextlib import contextmanager
from itertools import chain
from typing import Annotated, Literal
from urllib.parse import quote, urlsplit, urlunsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel, Field, StringConstraints
from starlette.background import BackgroundTask
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from . import report_document
from .db import Database, Scope, new_id, now, require_case
from .evidence_files import (
    CHUNK_SIZE, FILE_LIMIT, SAFE_RASTER, bounded_request, open_verified_attachment, remove_attachment_files, store_original,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS report (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    scope TEXT NOT NULL CHECK (scope IN ('people','companies')),
    title TEXT NOT NULL,
    selection TEXT NOT NULL CHECK (json_valid(selection)),
    snapshot TEXT NOT NULL CHECK (json_valid(snapshot)),
    sections TEXT NOT NULL CHECK (json_valid(sections)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    snapshot_at TEXT NOT NULL,
    UNIQUE (case_id,id)
);
CREATE INDEX IF NOT EXISTS report_context ON report(case_id, scope, updated_at);
CREATE TABLE IF NOT EXISTS report_file (
    id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL,
    report_id TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('image','pdf')),
    name TEXT NOT NULL,
    size INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL,
    media_type TEXT NOT NULL,
    FOREIGN KEY (case_id,report_id) REFERENCES report(case_id,id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS report_file_context ON report_file(case_id, report_id, kind);
"""

EvidenceField = Literal["title", "description", "url", "source", "tools", "date", "validation", "confidence"]
Section = Literal["summary", "scope", "evidence", "validation", "conclusions"]
Block = Literal["scope", "evidence"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]
Text = Annotated[str, StringConstraints(max_length=32_000)]
Identifier = Annotated[str, StringConstraints(min_length=1, max_length=100)]
MAX_IMAGES_BYTES = FILE_LIMIT


class Selection(BaseModel):
    evidence_ids: list[Identifier] = Field(max_length=1000)
    omit_fields: dict[Identifier, list[EvidenceField]] = Field(default_factory=dict, max_length=1000)
    include_attachments: list[Identifier] = Field(default_factory=list, max_length=4000)


class CreateReport(BaseModel):
    title: Title
    scope: Scope
    selection: Selection | None = None


class EditReport(BaseModel):
    title: Title | None = None
    sections: dict[Section, Text] | None = None


class Preview(EditReport):
    block: Block | None = None
    selection: Selection | None = None


class Regenerate(BaseModel):
    block: Block
    selection: Selection | None = None
    token: Annotated[str, StringConstraints(min_length=64, max_length=64)]


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _decode(row) -> dict:
    result = dict(row)
    for key in ("selection", "snapshot", "sections"):
        result[key] = json.loads(row[key])
    return result


def remap_report(report_row: dict, id_map: dict[str, str]) -> dict:
    """Remap stored report JSON when importing a case copy; keep truly historical references."""
    result = dict(report_row)
    get = lambda key: id_map.get(key, key)
    for key in ("id", "case_id"):
        result[key] = get(result[key])
    selection = json.loads(result["selection"])
    selection["evidence_ids"] = [get(key) for key in selection["evidence_ids"]]
    selection["omit_fields"] = {get(key): fields for key, fields in selection["omit_fields"].items()}
    selection["include_attachments"] = [get(key) for key in selection["include_attachments"]]
    snapshot = json.loads(result["snapshot"])
    for item in snapshot["evidence"]:
        item["id"] = get(item["id"])
        for image in item["images"]:
            image["attachment_id"] = get(image["attachment_id"])
            image["file_id"] = get(image["file_id"])
    result["selection"] = _json(selection)
    result["snapshot"] = _json(snapshot)
    return result


def _find_report(conn, case_id: str, report_id: str) -> dict:
    row = conn.execute("SELECT * FROM report WHERE case_id=? AND id=?", (case_id, report_id)).fetchone()
    if row is None:
        raise HTTPException(404, "Informe no encontrado")
    return _decode(row)


def _evidence_rows(conn, case_id: str, scope: str) -> dict:
    return {row["id"]: row for row in conn.execute(
        "SELECT id,revision,state,title,description,url,source,acquired_at,confidence,validation_method,validated_at "
        "FROM evidence WHERE case_id=? AND scope=? ORDER BY acquired_at,id", (case_id, scope),
    )}


def _attachments(conn, case_id: str, scope: str) -> dict:
    result = {}
    for row in conn.execute(
        "SELECT a.* FROM attachment a JOIN evidence e ON e.id=a.evidence_id "
        "WHERE e.case_id=? AND e.scope=? ORDER BY a.created_at,a.id", (case_id, scope),
    ):
        if row["media_type"] in SAFE_RASTER:
            result.setdefault(row["evidence_id"], []).append(row)
    return result


def _reference_changes(conn, report: dict, rows: dict) -> list[dict]:
    snapshot = report["snapshot"]
    moves = {}
    splits = set()
    for row in conn.execute(
        "SELECT evidence_id,related_id,kind FROM evidence_change WHERE case_id=? AND created_at>=? "
        "AND kind IN ('merge','split') ORDER BY created_at", (report["case_id"], snapshot["evidence_at"]),
    ):
        if row["kind"] == "merge" and row["related_id"]:
            moves[row["evidence_id"]] = row["related_id"]
        elif row["kind"] == "split":
            splits.add(row["evidence_id"])
    result = []
    for item in snapshot["evidence"]:
        key = item["id"]
        if key not in rows:
            target = moves.get(key)
            visited = {key}
            while target in moves and target not in visited:
                visited.add(target)
                target = moves[target]
            if target in rows:
                result.append({"id": key, "status": "merged", "related_id": target})
            else:
                result.append({"id": key, "status": "missing"})
        elif key in splits:
            result.append({"id": key, "status": "split"})
        elif rows[key]["revision"] != item["revision"]:
            result.append({"id": key, "status": "changed"})
    return result


def _selection(value: Selection | None, rows: dict, changes: Sequence[dict] = ()) -> dict:
    if value is None:
        selected = [key for key, row in rows.items() if row["state"] != "discarded"]
        if len(selected) > 1000:
            raise HTTPException(422, "Seleccione hasta 1000 evidencias para el informe")
        return {"evidence_ids": selected, "omit_fields": {}, "include_attachments": []}
    aliases = {change["id"]: change.get("related_id") for change in changes}
    selected = set()
    for key in value.evidence_ids:
        if key in rows:
            selected.add(key)
        elif key in aliases:
            if aliases[key] is not None:
                selected.add(aliases[key])
        else:
            raise HTTPException(422, "La selección incluye una evidencia ajena o inexistente")
    fields: dict[str, set] = {}
    for key, omissions in value.omit_fields.items():
        target = key if key in rows else aliases.get(key)
        if target is not None and omissions:
            fields.setdefault(target, set()).update(omissions)
    return {"evidence_ids": [key for key in rows if key in selected],
            "omit_fields": {key: sorted(omissions) for key, omissions in fields.items()},
            "include_attachments": sorted(set(value.include_attachments))}


def _source(value: str | None, *, label: bool = False) -> str:
    """Keep human source labels and public URL paths; never publish credentials/query/fragment."""
    if not value:
        return ""
    try:
        parsed = urlsplit(value)
        if parsed.scheme in ("http", "https") and parsed.hostname and not (parsed.username or parsed.password):
            return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))
        if label and not parsed.scheme and not parsed.netloc:
            return value
    except ValueError:
        pass
    return ""


def _snapshot(conn, case_id, scope, rows, selection, context, previous, at) -> dict:
    old_images = {image["attachment_id"]: image for item in previous["evidence"] for image in item["images"]}
    old_dates = {tool["tool_id"]: tool["counted_at"] for tool in previous["citations"]}
    observations = {}
    for row in conn.execute(
        "SELECT o.evidence_id,o.source,o.tool_id,o.tool_name,o.tool_version FROM observation o "
        "JOIN evidence e ON e.id=o.evidence_id WHERE e.case_id=? AND e.scope=? ORDER BY o.observed_at,o.id",
        (case_id, scope),
    ):
        observations.setdefault(row["evidence_id"], []).append(row)
    attachments = _attachments(conn, case_id, scope)
    include_attachments = set(selection["include_attachments"])
    include_attachments.intersection_update(row["id"] for group in attachments.values() for row in group)
    selection["include_attachments"] = sorted(include_attachments)
    result = []
    citations: dict[str, dict] = {}
    image_bytes = 0
    for key in selection["evidence_ids"]:
        row = rows[key]
        omit = set(selection["omit_fields"].get(key, ()))
        item = {"id": key, "revision": row["revision"], "state": row["state"], "images": []}
        for field in ("title", "description", "confidence"):
            if field not in omit and row[field] is not None:
                item[field] = row[field]
        if "url" not in omit and (url := _source(row["url"])):
            item["url"] = url
        if "date" not in omit:
            item["acquired_at"] = row["acquired_at"]
        if row["state"] == "validated" and "validation" not in omit:
            item["validation_method"] = row["validation_method"]
            if "date" not in omit:
                item["validated_at"] = row["validated_at"]
        provenance = observations.get(key, ())
        if "source" not in omit:
            public_url = _source(row["url"])
            sources = (_source(origin, label=True) for origin in chain((row["source"],), (obs["source"] for obs in provenance)))
            item["sources"] = list(dict.fromkeys(source for source in sources if source and source != public_url))
        if "tools" not in omit:
            seen_versions = set()
            latest = {}
            item["tools"] = []
            for obs in provenance:
                if tool_id := obs["tool_id"]:
                    historical = (tool_id, obs["tool_name"], obs["tool_version"])
                    if historical not in seen_versions:
                        seen_versions.add(historical)
                        item["tools"].append(dict(zip(("tool_id", "tool_name", "tool_version"), historical)))
                    latest[tool_id] = obs
            for tool_id, obs in latest.items():
                metric = citations.setdefault(tool_id, {"tool_id": tool_id, "active_evidence": 0,
                                                         "validated_evidence": 0, "counted_at": old_dates.get(tool_id, at)})
                metric.update(tool_name=obs["tool_name"], tool_version=obs["tool_version"])
                metric["active_evidence"] += row["state"] != "discarded"
                metric["validated_evidence"] += row["state"] == "validated"
        for attachment in attachments.get(key, ()):
            aid = attachment["id"]
            if aid not in include_attachments:
                continue
            image_bytes += attachment["size"]
            if image_bytes > MAX_IMAGES_BYTES:
                raise HTTPException(422, "Las imágenes seleccionadas superan 16 MiB; omita alguna antes de guardar")
            image = {field: attachment[field] for field in ("name", "size", "sha256", "media_type")}
            old = old_images.get(aid)
            image.update(attachment_id=aid, file_id=old["file_id"] if old and old["sha256"] == image["sha256"] else None)
            item["images"].append(image)
        result.append(item)
    return {"context": context, "evidence": result, "evidence_at": at,
            "citations": sorted(citations.values(), key=lambda tool: (
                -tool["validated_evidence"], -tool["active_evidence"], (tool["tool_name"] or "").casefold(), tool["tool_id"],
            ))}


def _public(conn, report: dict) -> dict:
    case_id, scope = report["case_id"], report["scope"]
    rows = _evidence_rows(conn, case_id, scope)
    attachments = _attachments(conn, case_id, scope)
    return {**{key: value for key, value in report.items() if key != "snapshot"},
            "stale": _reference_changes(conn, report, rows),
            "options": [{"id": row["id"], "title": row["title"], "state": row["state"],
                         "attachments": [{"id": a["id"], "name": a["name"]} for a in attachments.get(row["id"], ())]}
                        for row in rows.values()],
            "tools": [{key: value for key, value in item.items() if key != "counted_at"}
                      for item in report["snapshot"]["citations"]],
            "pdfs": [dict(row) for row in conn.execute(
                "SELECT id,name,size,created_at FROM report_file WHERE case_id=? AND report_id=? AND kind='pdf' ORDER BY created_at,id",
                (case_id, report["id"]),
            )]}


def _document(db: Database, report: dict) -> str:
    def image_url(image: dict) -> str:
        record = {**image, "id": image["file_id"] or image["attachment_id"]}
        with _verified(db, record) as stream:
            data = base64.b64encode(stream.read()).decode("ascii")
        return f"data:{image['media_type']};base64,{data}"

    return report_document.render(report["title"], report["scope"], report["created_at"],
                                  report["sections"], report["snapshot"], image_url)


def _verified(db: Database, record):
    try:
        return open_verified_attachment(db.root, record)
    except (OSError, ValueError) as exc:
        raise HTTPException(409, "No se puede comprobar la integridad de un archivo del informe") from exc


@contextmanager
def _file_changes(db: Database):
    created, retired = [], []
    with db.lock:
        try:
            with db.transaction() as conn:
                yield conn, created, retired
        except BaseException:
            remove_attachment_files(db.root, created)
            raise
        remove_attachment_files(db.root, retired)


def _chunks(stream):
    try:
        while chunk := stream.read(CHUNK_SIZE):
            yield chunk
    finally:
        stream.close()


def _save_images(db, conn, report, created, retired):
    existing = {row["id"] for row in conn.execute(
        "SELECT id FROM report_file WHERE case_id=? AND report_id=? AND kind='image'", (report["case_id"], report["id"]),
    )}
    for item in report["snapshot"]["evidence"]:
        for image in item["images"]:
            if image["file_id"]:
                existing.discard(image["file_id"])
                continue
            image["file_id"] = file_id = new_id()
            with _verified(db, {**image, "id": image["attachment_id"]}) as original:
                store_original(db.root, file_id, image["name"], original, FILE_LIMIT)
            created.append(file_id)
            conn.execute("INSERT INTO report_file VALUES (?,?,?,?,?,?,?,?,?)", (
                file_id, report["case_id"], report["id"], "image", image["name"], image["size"], image["sha256"],
                report["snapshot_at"], image["media_type"],
            ))
    for file_id in existing:
        conn.execute("DELETE FROM report_file WHERE id=?", (file_id,))
        retired.append(file_id)


def _candidate(conn, report, block, selection, at):
    result = {**report, "snapshot": dict(report["snapshot"]), "snapshot_at": at}
    case = require_case(conn, report["case_id"])
    if block == "scope":
        if selection is not None:
            raise HTTPException(422, "La selección solo se modifica en el bloque de evidencias")
        result["snapshot"]["context"] = {"case_name": case["name"]}
    else:
        rows = _evidence_rows(conn, report["case_id"], report["scope"])
        stale = _reference_changes(conn, report, rows)
        result["selection"] = _selection(selection or Selection.model_validate(report["selection"]), rows, stale)
        result["snapshot"] = _snapshot(conn, report["case_id"], report["scope"], rows, result["selection"],
                                       report["snapshot"]["context"], report["snapshot"], at)
    return result


def _token(block: Block, current: dict, candidate: dict) -> str:
    snapshot = dict(candidate["snapshot"])
    snapshot.pop("evidence_at", None)
    snapshot["citations"] = [{key: value for key, value in tool.items() if key != "counted_at"}
                             for tool in snapshot["citations"]]
    values = (block, current["id"], current["updated_at"], candidate["selection"], snapshot)
    return hashlib.sha256(_json(values).encode()).hexdigest()


def _impact(report, candidate):
    before = {item["id"]: item for item in report["snapshot"]["evidence"]}
    after = {item["id"]: item for item in candidate["snapshot"]["evidence"]}
    return {"added": len(after.keys() - before.keys()), "removed": len(before.keys() - after.keys()),
            "changed": sum(before[key] != after[key] for key in before.keys() & after.keys()),
            "scope_changed": candidate["snapshot"]["context"] != report["snapshot"]["context"]}


def insert_report(conn, case, scope: str, title: str, selection_body: Selection | None = None) -> dict:
    """New draft with the default selection, a snapshot and the initial text of every section."""
    rows = _evidence_rows(conn, case["id"], scope)
    selection = _selection(selection_body, rows)
    at, report_id = now(), new_id()
    snapshot = _snapshot(conn, case["id"], scope, rows, selection, {"case_name": case["name"]},
                         {"evidence": [], "citations": []}, at)
    sections = report_document.initial_sections(case["name"], scope)
    conn.execute("INSERT INTO report VALUES (?,?,?,?,?,?,?,?,?,?)", (
        report_id, case["id"], scope, title, _json(selection), _json(snapshot), _json(sections), at, at, at,
    ))
    return dict(id=report_id, case_id=case["id"], scope=scope, title=title, selection=selection,
                snapshot=snapshot, sections=sections, created_at=at, updated_at=at, snapshot_at=at)


def router(db: Database) -> APIRouter:
    api = APIRouter(prefix="/api/cases/{case_id}/reports")

    @api.get("")
    def list_reports(case_id: str, scope: Scope):
        with db.transaction() as conn:
            require_case(conn, case_id)
            return [dict(row) for row in conn.execute(
                "SELECT id,title,created_at,updated_at FROM report WHERE case_id=? AND scope=? "
                "ORDER BY updated_at DESC,id", (case_id, scope),
            )]

    @api.post("", status_code=201)
    def create(case_id: str, body: CreateReport):
        with _file_changes(db) as (conn, created, retired):
            report = insert_report(conn, require_case(conn, case_id), body.scope, body.title, body.selection)
            _save_images(db, conn, report, created, retired)
            report_id, snapshot = report["id"], report["snapshot"]
            conn.execute("UPDATE report SET snapshot=? WHERE id=?", (_json(snapshot), report_id))
            return _public(conn, report)

    @api.get("/{report_id}")
    def details(case_id: str, report_id: str):
        with db.transaction() as conn:
            return _public(conn, _find_report(conn, case_id, report_id))

    @api.patch("/{report_id}")
    def save(case_id: str, report_id: str, body: EditReport):
        with db.transaction() as conn:
            report = _find_report(conn, case_id, report_id)
            report["title"] = body.title or report["title"]
            report["sections"] = {**report["sections"], **(body.sections or {})}
            report["updated_at"] = now()
            conn.execute("UPDATE report SET title=?,sections=?,updated_at=? WHERE id=?", (
                report["title"], _json(report["sections"]), report["updated_at"], report_id,
            ))
            return _public(conn, report)

    @api.post("/{report_id}/preview")
    def preview(case_id: str, report_id: str, body: Preview):
        with db.transaction() as conn:
            report = _find_report(conn, case_id, report_id)
            if body.block:
                if body.title is not None or body.sections is not None:
                    raise HTTPException(422, "Guarde el texto antes de revisar la regeneración")
                candidate = _candidate(conn, report, body.block, body.selection, now())
                return {"html": _document(db, candidate), "token": _token(body.block, report, candidate),
                        "impact": _impact(report, candidate)}
            if body.selection is not None:
                raise HTTPException(422, "Seleccione un bloque para revisar el impacto")
            report["title"] = body.title or report["title"]
            report["sections"] = {**report["sections"], **(body.sections or {})}
            return {"html": _document(db, report)}

    @api.post("/{report_id}/regenerate")
    def regenerate(case_id: str, report_id: str, body: Regenerate):
        with _file_changes(db) as (conn, created, retired):
            report = _find_report(conn, case_id, report_id)
            candidate = _candidate(conn, report, body.block, body.selection, now())
            if body.token != _token(body.block, report, candidate):
                raise HTTPException(409, "El informe o sus fuentes cambiaron. Vuelva a revisar el impacto.")
            if body.block == "evidence":
                _save_images(db, conn, candidate, created, retired)
            candidate["updated_at"] = candidate["snapshot_at"]
            conn.execute("UPDATE report SET selection=?,snapshot=?,snapshot_at=?,updated_at=? WHERE id=?", (
                _json(candidate["selection"]), _json(candidate["snapshot"]), candidate["snapshot_at"], candidate["updated_at"], report_id,
            ))
            return _public(conn, candidate)

    @api.get("/{report_id}/print", response_class=HTMLResponse)
    def print_report(case_id: str, report_id: str, download: bool = False):
        with db.transaction() as conn:
            report = _find_report(conn, case_id, report_id)
            headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                       "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'"}
            if download:
                headers["Content-Disposition"] = f'attachment; filename="informe-{report["id"]}.html"'
            return HTMLResponse(_document(db, report), headers=headers)

    @api.post("/{report_id}/pdf", status_code=201)
    async def upload_pdf(case_id: str, report_id: str, request: Request):
        async with bounded_request(request, FILE_LIMIT + 512 * 1024).form(max_files=1, max_fields=0) as form:
            file = form.get("file")
            if not isinstance(file, UploadFile):
                raise HTTPException(422, "Seleccione un archivo PDF")
            return await run_in_threadpool(attach_pdf, case_id, report_id, file)

    def attach_pdf(case_id: str, report_id: str, file: UploadFile):
        name = file.filename or ""
        if not name.lower().endswith(".pdf"):
            raise HTTPException(422, "Nombre de PDF no válido")
        size = file.file.seek(0, os.SEEK_END)
        if size > FILE_LIMIT:
            raise HTTPException(413, "El PDF supera 16 MiB")
        file.file.seek(0)
        if file.file.read(5) != b"%PDF-":
            raise HTTPException(422, "El archivo no parece un PDF")
        file.file.seek(max(0, size - 1024))
        if b"%%EOF" not in file.file.read():
            raise HTTPException(422, "El PDF está incompleto")
        file.file.seek(0)
        with _file_changes(db) as (conn, created, _):
            _find_report(conn, case_id, report_id)
            file_id, at = new_id(), now()
            try:
                size, digest, media_type = store_original(db.root, file_id, name, file.file, FILE_LIMIT)
            except ValueError as exc:
                raise HTTPException(422, str(exc)) from exc
            created.append(file_id)
            conn.execute("INSERT INTO report_file VALUES (?,?,?,?,?,?,?,?,?)", (
                file_id, case_id, report_id, "pdf", name, size, digest, at, media_type,
            ))
            return dict(id=file_id, name=name, size=size, created_at=at)

    @api.get("/{report_id}/files/{file_id}")
    def download_pdf(case_id: str, report_id: str, file_id: str):
        with db.transaction() as conn:
            row = conn.execute("SELECT * FROM report_file WHERE case_id=? AND report_id=? AND id=? AND kind='pdf'",
                               (case_id, report_id, file_id)).fetchone()
            if row is None:
                raise HTTPException(404, "PDF no encontrado")
            stream = _verified(db, row)
            return StreamingResponse(_chunks(stream), media_type="application/pdf", background=BackgroundTask(stream.close), headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(row['name'], safe='')}",
                "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
            })

    @api.delete("/{report_id}", status_code=204)
    def delete(case_id: str, report_id: str, confirm: bool = False):
        if not confirm:
            raise HTTPException(409, "Confirme que desea eliminar el informe")
        with _file_changes(db) as (conn, _, retired):
            _find_report(conn, case_id, report_id)
            retired.extend(row["id"] for row in conn.execute(
                "SELECT id FROM report_file WHERE case_id=? AND report_id=?", (case_id, report_id),
            ))
            conn.execute("DELETE FROM report WHERE case_id=? AND id=?", (case_id, report_id))
            return Response(status_code=204)

    return api
