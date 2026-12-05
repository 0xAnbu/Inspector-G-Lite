"""Case evidence and immutable observation provenance for the Lite application."""

import json
import re
import sqlite3
from collections import defaultdict
from typing import Annotated, Literal
from urllib.parse import quote, urlsplit

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.background import BackgroundTask
from starlette.datastructures import UploadFile
from starlette.responses import Response, StreamingResponse

from .db import Database, Scope, new_id, now, require_case
from .evidence_files import (
    CHUNK_SIZE, FILE_COUNT, SAFE_RASTER, TOTAL_LIMIT, bounded_request, open_verified_attachment,
    remove_attachment_files as remove_attachment_files, store_original,
    verified_attachment as verified_attachment,
)
from .evidence_values import (
    assertion, canonical_url, cosmetic_key, fact_key, fold, invalid, parse_observed_at,
    safe_observation, serialized, source_identity, text,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    scope TEXT NOT NULL CHECK (scope IN ('people','companies')), kind TEXT NOT NULL,
    title TEXT NOT NULL, description TEXT NOT NULL, url TEXT, canonical_url TEXT,
    state TEXT NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','validated','discarded')),
    confidence INTEGER CHECK (confidence BETWEEN 0 AND 100), acquired_at TEXT NOT NULL,
    validation_method TEXT, validated_at TEXT, updated_at TEXT NOT NULL, fact_key TEXT,
    source TEXT, tool_id TEXT, tool_name TEXT, tool_version TEXT, notice TEXT,
    revision INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS evidence_case ON evidence(case_id, scope, state, updated_at);
CREATE INDEX IF NOT EXISTS evidence_resource ON evidence(case_id, scope, canonical_url);
CREATE TABLE IF NOT EXISTS observation (
    id TEXT PRIMARY KEY, evidence_id TEXT NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    tool_id TEXT, tool_name TEXT, tool_version TEXT, execution_id TEXT, source TEXT,
    data TEXT NOT NULL, original TEXT NOT NULL, observed_at TEXT NOT NULL, event_id TEXT NOT NULL,
    kind TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL, url TEXT,
    canonical_url TEXT, fact_key TEXT, assertion TEXT NOT NULL, graph_url TEXT, graph_source TEXT
);
CREATE INDEX IF NOT EXISTS observation_evidence ON observation(evidence_id, observed_at, id);
CREATE INDEX IF NOT EXISTS observation_fact ON observation(fact_key) WHERE fact_key IS NOT NULL;
CREATE TABLE IF NOT EXISTS evidence_event (
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE, scope TEXT NOT NULL,
    event_id TEXT NOT NULL, observation_id TEXT REFERENCES observation(id) ON DELETE SET NULL,
    PRIMARY KEY (case_id, scope, event_id)
);
CREATE TABLE IF NOT EXISTS attachment (
    id TEXT PRIMARY KEY, evidence_id TEXT NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    name TEXT NOT NULL, size INTEGER NOT NULL, sha256 TEXT NOT NULL, created_at TEXT NOT NULL,
    media_type TEXT NOT NULL, observation_id TEXT REFERENCES observation(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS attachment_evidence ON attachment(evidence_id);
CREATE TABLE IF NOT EXISTS evidence_validation (
    id INTEGER PRIMARY KEY, evidence_id TEXT NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    origin_id TEXT NOT NULL, previous_state TEXT NOT NULL, state TEXT NOT NULL,
    method TEXT, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS evidence_validation_evidence ON evidence_validation(evidence_id);
CREATE TABLE IF NOT EXISTS evidence_change (
    id INTEGER PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    evidence_id TEXT NOT NULL, related_id TEXT, kind TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS evidence_change_case ON evidence_change(case_id, evidence_id, id);
"""

_BASE = "/api/cases/{case_id}/evidence"
State = Literal["pending", "validated", "discarded"]
ListState = Literal["active", "all", "pending", "validated", "discarded"]
Method = Literal["manual", "contraste", "documental", "tecnico", "otro"]
Confidence = Annotated[int, Field(strict=True, ge=0, le=100)]
_KIND = re.compile(r"[a-z][a-z0-9_-]{0,39}")
_NOTICE_MATERIAL = "Una observación nueva contiene información material. Revisa la validación."
_NOTICE_DISCARDED = "Hay una observación nueva; la evidencia sigue descartada."
_NOTICE_CONSOLIDATED = "La agrupación ha cambiado. Revisa la evidencia y las selecciones de informes."


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Create(_Input):
    description: str
    url: str | None = None
    title: str | None = None
    kind: str = "note"
    source: str | None = None
    tool_id: str | None = None
    tool_name: str | None = None
    tool_version: str | None = None
    confidence: Confidence | None = None
    event_id: str | None = None


class Edit(_Input):
    description: str | None = None
    url: str | None = None
    title: str | None = None
    kind: str | None = None
    source: str | None = None
    tool_id: str | None = None
    tool_name: str | None = None
    tool_version: str | None = None
    confidence: Confidence | None = None
    revision: int | None = None


class Review(_Input):
    state: State
    method: Method | None = None
    confidence: Confidence | None = None


class Merge(_Input):
    source_ids: list[str] = Field(min_length=1, max_length=50)
    confirm: bool


class Split(_Input):
    observation_ids: list[str] = Field(min_length=1, max_length=1000)
    attachment_ids: list[str] = Field(default_factory=list, max_length=100)
    confirm: bool




def _get(conn: sqlite3.Connection, case_id: str, scope: Scope, evidence_id: str) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM evidence WHERE case_id=? AND scope=? AND id=?", (case_id, scope, evidence_id)).fetchone()
    if row is None:
        raise HTTPException(404, "Evidencia no encontrada")
    return row


def _checked_kind(kind) -> str:
    if not isinstance(kind, str) or not _KIND.fullmatch(kind.strip().lower()):
        raise invalid("Tipo de evidencia inválido")
    return kind.strip().lower()


def _source(source, url):
    value = text(source, limit=4000) or url
    if value and value.lower().startswith(("https://", "http://")):
        canonical_url(value)
    return value


def _log(conn, case_id, evidence_id, kind, timestamp, related_id=None):
    conn.execute("INSERT INTO evidence_change(case_id,evidence_id,related_id,kind,created_at) VALUES (?,?,?,?,?)",
                 (case_id, evidence_id, related_id, kind, timestamp))


def _touch(conn, row, kind, timestamp):
    conn.execute("UPDATE evidence SET updated_at=?,revision=revision+1 WHERE id=?", (timestamp, row["id"]))
    _log(conn, row["case_id"], row["id"], kind, timestamp)


def _transition(conn, row, state, timestamp, method=None, notice=None):
    if row["state"] == state and (state != "validated" or row["validation_method"] == method):
        return False
    conn.execute("""UPDATE evidence SET state=?,validation_method=?,validated_at=?,notice=? WHERE id=?""",
                 (state, method if state == "validated" else None, timestamp if state == "validated" else None,
                  notice, row["id"]))
    conn.execute("""INSERT INTO evidence_validation(evidence_id,origin_id,previous_state,state,method,created_at)
                    VALUES (?,?,?,?,?,?)""", (row["id"], row["id"], row["state"], state, method, timestamp))
    return True


def _replay(conn, case_id, scope, event_id):
    event = conn.execute("""SELECT o.evidence_id FROM evidence_event v
                            LEFT JOIN observation o ON o.id=v.observation_id
                            WHERE v.case_id=? AND v.scope=? AND v.event_id=?""", (case_id, scope, event_id)).fetchone()
    if event is not None and event["evidence_id"] is None:
        raise HTTPException(409, "El resultado de este evento se eliminó")
    return event["evidence_id"] if event is not None else None


def _insert_evidence(conn, *, case_id, scope, kind, title, description, url, resource, source,
                     tool_id, tool_name, tool_version, confidence, key, acquired, timestamp):
    evidence_id = new_id()
    conn.execute("""INSERT INTO evidence(id,case_id,scope,kind,title,description,url,canonical_url,source,
                    tool_id,tool_name,tool_version,confidence,fact_key,acquired_at,updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                 (evidence_id, case_id, scope, kind, title, description, url, resource, source,
                  tool_id, tool_name, tool_version, confidence, key, acquired, timestamp))
    return evidence_id


def ingest(conn: sqlite3.Connection, *, case_id: str, scope: Scope, kind: str, title: str | None,
           description: str, url: str | None, tool_id: str | None, tool_name: str | None,
           tool_version: str | None, execution_id: str | None, source: str | None, data: dict,
           original, event_id: str, observed_at: str | None = None) -> str:
    """Record an adapter's structured, positive observation in its caller's transaction."""
    return _ingest(conn, case_id=case_id, scope=scope, kind=kind, title=title, description=description,
                   url=url, tool_id=tool_id, tool_name=tool_name, tool_version=tool_version,
                   execution_id=execution_id, source=source, data=data, original=original,
                   event_id=event_id, observed_at=observed_at, automatic=True)


def _ingest(conn, *, case_id, scope, kind, title, description, url, tool_id, tool_name, tool_version,
            execution_id, source, data, original, event_id, observed_at=None, confidence=None, automatic=False):
    require_case(conn, case_id)
    event_id = text(event_id, limit=300, required=True)
    replay = _replay(conn, case_id, scope, event_id)
    if replay is not None:
        return replay
    kind = _checked_kind(kind)
    if kind in {"error", "negative", "empty", "blocked", "traceback", "timeout", "no_result", "failed"}:
        raise invalid("Un resultado técnico no es evidencia")
    url = text(url, limit=4000)
    resource = canonical_url(url)
    source = _source(source, url)
    description = text(description, limit=16000, required=True)
    title = text(title, limit=300) or description[:100] or (urlsplit(resource).netloc if resource else "")
    if not (resource or source or automatic):
        raise invalid("Indica una procedencia si no hay URL")
    tool_id = text(tool_id, limit=180)
    tool_name = text(tool_name, limit=300)
    tool_version = text(tool_version, limit=180)
    execution_id = text(execution_id, limit=180)
    data = safe_observation(data, mapping=True)
    original = safe_observation(original)
    timestamp = now()
    observed_at = parse_observed_at(observed_at, timestamp)
    key = fact_key(kind, resource, data) if automatic else None
    claim = assertion(data)
    existing = []
    if key is not None:
        existing = conn.execute("""SELECT DISTINCT e.* FROM observation o JOIN evidence e ON e.id=o.evidence_id
                                    WHERE e.case_id=? AND e.scope=? AND o.fact_key=? LIMIT 2""",
                                (case_id, scope, key)).fetchall()
    if len(existing) == 1:
        row = existing[0]
        evidence_id = row["id"]
        if row["state"] == "validated":
            same = conn.execute("SELECT 1 FROM observation WHERE evidence_id=? AND fact_key=? AND assertion=? LIMIT 1",
                                (evidence_id, key, claim)).fetchone()
            if not same:
                _transition(conn, row, "pending", timestamp, notice=_NOTICE_MATERIAL)
        elif row["state"] == "discarded":
            conn.execute("UPDATE evidence SET notice=? WHERE id=?", (_NOTICE_DISCARDED, evidence_id))
        _touch(conn, row, "observation", timestamp)
    else:
        evidence_id = _insert_evidence(conn, case_id=case_id, scope=scope, kind=kind, title=title,
                                       description=description, url=url, resource=resource, source=source,
                                       tool_id=tool_id, tool_name=tool_name, tool_version=tool_version,
                                       confidence=confidence, key=key, acquired=observed_at, timestamp=timestamp)
    observation_id = new_id()
    conn.execute("""INSERT INTO observation(id,evidence_id,tool_id,tool_name,tool_version,execution_id,source,data,
                    original,observed_at,event_id,kind,title,description,url,canonical_url,fact_key,assertion,graph_url,graph_source)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                 (observation_id, evidence_id, tool_id, tool_name, tool_version, execution_id, source, serialized(data),
                  serialized(original), observed_at, event_id, kind, title, description, url, resource, key, claim, resource, source))
    conn.execute("INSERT INTO evidence_event(case_id,scope,event_id,observation_id) VALUES (?,?,?,?)",
                 (case_id, scope, event_id, observation_id))
    return evidence_id


def case_attachment_ids(conn: sqlite3.Connection, case_id: str) -> list[str]:
    return [row["id"] for row in conn.execute("""SELECT a.id FROM attachment a JOIN evidence e ON e.id=a.evidence_id
                                                 WHERE e.case_id=?""", (case_id,))]


def _counts(rows, observations):
    grouped = defaultdict(list)
    for observation in observations:
        grouped[observation["evidence_id"]].append(observation)
    for row in rows:
        seen = grouped[row["id"]]
        tools = {o["tool_id"] or o["tool_name"] for o in seen if o["tool_id"] or o["tool_name"]}
        names = {o["tool_name"] for o in seen if o["tool_name"]}
        if row["tool_id"] or row["tool_name"]:
            tools.add(row["tool_id"] or row["tool_name"])
            if row["tool_name"]:
                names.add(row["tool_name"])
        row["tool_names"] = sorted(names, key=fold)
        row["tool_count"] = len(tools)
        row["observation_count"] = len(seen)
        sources = {source_identity(o["source"]) for o in seen if o["source"] and fold(o["source"]) not in {"desconocida", "desconocido"}}
        row["source_count"] = len(sources)
    return rows


def _detail(conn, row):
    evidence_id = row["id"]
    observations = [dict(o) for o in conn.execute("""SELECT id,evidence_id,tool_id,tool_name,tool_version,execution_id,
                      source,data,original,observed_at,event_id,kind,title,description,url
                      FROM observation WHERE evidence_id=? ORDER BY observed_at,rowid""", (evidence_id,))]
    for observation in observations:
        observation["data"] = json.loads(observation["data"])
        observation["original"] = json.loads(observation["original"])
    detail = _counts([dict(row)], observations)[0]
    detail["observations"] = observations
    detail["attachments"] = [dict(a) for a in conn.execute("SELECT * FROM attachment WHERE evidence_id=? ORDER BY created_at,id", (evidence_id,))]
    detail["validation_history"] = [dict(r) for r in conn.execute("""SELECT origin_id,previous_state,state,method,created_at
                                             FROM evidence_validation WHERE evidence_id=? ORDER BY id""", (evidence_id,))]
    detail["suggestions"] = []
    if row["canonical_url"]:
        detail["suggestions"] = [dict(r) for r in conn.execute("""SELECT id,title,kind,state FROM evidence
                                        WHERE case_id=? AND scope=? AND canonical_url=? AND id<>?
                                          AND state<>'discarded' ORDER BY updated_at DESC,id LIMIT 30""",
                                        (row["case_id"], row["scope"], row["canonical_url"], evidence_id))]
    return detail


def _list(conn, case_id, scope, state, kind, query):
    params = [case_id, scope]
    filters = ["e.case_id=?", "e.scope=?"]
    if state == "active":
        filters.append("e.state<>'discarded'")
    elif state != "all":
        filters.append("e.state=?")
        params.append(state)
    if kind:
        filters.append("e.kind=?")
        params.append(_checked_kind(kind))
    if query and query.strip():
        conn.create_function("evidence_fold", 1, fold, deterministic=True)
        query = fold(query.strip())
        filters.append("""(instr(evidence_fold(e.title||' '||e.description||' '||coalesce(e.url,'')||' '||
                           coalesce(e.source,'')||' '||coalesce(e.tool_name,'')),?)>0 OR
                       EXISTS (SELECT 1 FROM observation o WHERE o.evidence_id=e.id AND
                           instr(evidence_fold(o.title||' '||o.description||' '||coalesce(o.url,'')||' '||
                           coalesce(o.source,'')||' '||coalesce(o.tool_name,'')),?)>0))""")
        params.extend([query, query])
    where = " AND ".join(filters)
    rows = [dict(row) for row in conn.execute(f"SELECT e.* FROM evidence e WHERE {where} ORDER BY e.updated_at DESC, e.id", params)]
    if not rows:
        return rows
    return _counts(rows, conn.execute(f"""SELECT o.evidence_id,o.tool_id,o.tool_name,o.source FROM observation o
                                           JOIN evidence e ON e.id=o.evidence_id WHERE {where}""", params))


def _amend(conn, row, change):
    values = change.model_dump(exclude_unset=True, exclude={"revision"})
    if change.revision is not None and change.revision != row["revision"]:
        raise HTTPException(409, "La evidencia cambió. Vuelve a abrir la ficha antes de guardar.")
    limits = {"title": 300, "description": 16000, "url": 4000, "source": 4000,
              "tool_id": 180, "tool_name": 300, "tool_version": 180}
    for key in values.keys() & limits.keys():
        values[key] = text(values[key], limit=limits[key], required=key in {"title", "description"})
    if "kind" in values:
        values["kind"] = _checked_kind(values["kind"])
    if "url" in values:
        values["canonical_url"] = canonical_url(values["url"])
        if "source" not in values and row["source"] == row["url"]:
            values["source"] = values["url"]
    new_source = values.get("source", row["source"])
    new_url = values.get("url", row["url"])
    if "source" in values:
        values["source"] = new_source = _source(new_source, new_url)
    if not (new_source or new_url) and (row["source"] or row["url"]):
        raise invalid("Indica una procedencia si no hay URL")
    changes = {key: value for key, value in values.items() if row[key] != value}
    if not changes:
        return row
    material = any(key not in {"confidence", "url", "title", "description", "source"} or
                   (key in {"title", "description", "source"} and cosmetic_key(row[key]) != cosmetic_key(value))
                   for key, value in changes.items()) or ("canonical_url" in changes)
    timestamp = now()
    if material and row["state"] == "validated":
        _transition(conn, row, "pending", timestamp, notice="Cambió el contenido o la atribución. Revisa la validación.")
    if material:
        # The old observations remain historical; their former match keys no longer state the edited fact.
        changes["fact_key"] = None
        conn.execute("UPDATE observation SET fact_key=NULL WHERE evidence_id=?", (row["id"],))
    if "canonical_url" in changes:
        conn.execute("UPDATE observation SET graph_url=? WHERE evidence_id=? AND graph_url IS ?",
                     (changes["canonical_url"], row["id"], row["canonical_url"]))
    if "source" in changes:
        conn.execute("UPDATE observation SET graph_source=? WHERE evidence_id=? AND graph_source IS ?",
                     (changes["source"], row["id"], row["source"]))
    fields = ",".join(f"{key}=?" for key in changes)
    conn.execute(f"UPDATE evidence SET {fields} WHERE id=?", (*changes.values(), row["id"]))
    _touch(conn, row, "edit", timestamp)
    return _get(conn, row["case_id"], row["scope"], row["id"])


def _review(conn, row, payload):
    if payload.state == "validated" and not payload.method:
        raise invalid("Indica el método utilizado para validar")
    if payload.state != "validated" and payload.method:
        raise invalid("El método solo se registra al validar")
    if row["state"] == "discarded" and payload.state == "validated":
        raise HTTPException(409, "Restaura la evidencia antes de validarla")
    timestamp = now()
    changed = _transition(conn, row, payload.state, timestamp, payload.method)
    if "confidence" in payload.model_fields_set and row["confidence"] != payload.confidence:
        conn.execute("UPDATE evidence SET confidence=? WHERE id=?", (payload.confidence, row["id"]))
        changed = True
    if changed:
        _touch(conn, row, "state", timestamp)
    return _get(conn, row["case_id"], row["scope"], row["id"])


def _combine(conn, target, payload):
    if not payload.confirm or target["id"] in payload.source_ids:
        raise invalid("Confirma la agrupación de evidencias distintas")
    sources = []
    for source_id in dict.fromkeys(payload.source_ids):
        try:
            sources.append(_get(conn, target["case_id"], target["scope"], source_id))
        except HTTPException:
            if not conn.execute("""SELECT 1 FROM evidence_change WHERE case_id=? AND evidence_id=? AND related_id=? AND kind='merge'""",
                                (target["case_id"], source_id, target["id"])).fetchone():
                raise
    if not sources:
        return target
    from .graph import begin_merge, finish_merge

    timestamp = now()
    keys = [row["fact_key"] for row in [target, *sources]]
    all_validated = all(row["state"] == "validated" for row in [target, *sources])
    same_fact = keys[0] is not None and all(key == keys[0] for key in keys)
    ids = {row["id"]: target["id"] for row in sources}
    projected = begin_merge(conn, target["case_id"], target["scope"], ids)
    for row in sources:
        for table in ("observation", "attachment", "evidence_validation"):
            conn.execute(f"UPDATE {table} SET evidence_id=? WHERE evidence_id=?", (target["id"], row["id"]))
        _log(conn, row["case_id"], row["id"], "merge", timestamp, target["id"])
        conn.execute("DELETE FROM evidence WHERE id=?", (row["id"],))
    claims = conn.execute("SELECT count(DISTINCT assertion) FROM observation WHERE evidence_id=?", (target["id"],)).fetchone()[0]
    if not (all_validated and same_fact and claims == 1):
        _transition(conn, target, "pending", timestamp)
    confidence = min((row["confidence"] for row in [target, *sources]), key=lambda value: -1 if value is None else value)
    conn.execute("UPDATE evidence SET confidence=?,notice=? WHERE id=?", (confidence, _NOTICE_CONSOLIDATED, target["id"]))
    _touch(conn, target, "merge", timestamp)
    finish_merge(conn, target["case_id"], target["scope"], ids, projected)
    return _get(conn, target["case_id"], target["scope"], target["id"])


def _split(conn, row, payload):
    if not payload.confirm:
        raise invalid("Confirma la separación de observaciones")
    chosen = set(payload.observation_ids)
    observations = conn.execute("SELECT * FROM observation WHERE evidence_id=? ORDER BY observed_at,rowid", (row["id"],)).fetchall()
    selected = [o for o in observations if o["id"] in chosen]
    if len(selected) != len(chosen):
        if not selected:
            for previous in conn.execute("""SELECT related_id FROM evidence_change WHERE case_id=? AND evidence_id=?
                                           AND kind='split' ORDER BY id DESC""", (row["case_id"], row["id"])):
                stored = {r["id"] for r in conn.execute("SELECT id FROM observation WHERE evidence_id=?", (previous["related_id"],))}
                if stored == chosen:
                    return _get(conn, row["case_id"], row["scope"], previous["related_id"])
        raise invalid("Las observaciones deben pertenecer a la evidencia actual")
    if len(selected) == len(observations):
        raise invalid("Debe quedar al menos una observación en la evidencia original")
    attachments = conn.execute("SELECT id,observation_id FROM attachment WHERE evidence_id=?", (row["id"],)).fetchall()
    chosen_attachments = set(payload.attachment_ids)
    if not chosen_attachments.issubset({a["id"] for a in attachments if a["observation_id"] is None or a["observation_id"] in chosen}):
        raise invalid("Un adjunto seleccionado pertenece a una observación que no se separa")
    from .graph import begin_split, finish_split

    projected = begin_split(conn, row["case_id"], row["scope"])
    timestamp = now()
    first = selected[0]
    split_id = _insert_evidence(conn, case_id=row["case_id"], scope=row["scope"], kind=first["kind"], title=first["title"],
                                description=first["description"], url=first["url"], resource=first["canonical_url"],
                                source=first["source"], tool_id=first["tool_id"], tool_name=first["tool_name"],
                                tool_version=first["tool_version"], confidence=None, key=first["fact_key"],
                                acquired=first["observed_at"], timestamp=timestamp)
    conn.executemany("UPDATE observation SET evidence_id=? WHERE id=?", ((split_id, oid) for oid in chosen))
    conn.executemany("UPDATE attachment SET evidence_id=? WHERE id=?",
                     ((split_id, a["id"]) for a in attachments if a["id"] in chosen_attachments or a["observation_id"] in chosen))
    _transition(conn, row, "pending", timestamp)
    primary = ("kind", "title", "description", "url", "source")
    remaining = [o for o in observations if o["id"] not in chosen]
    if any(all(o[key] == row[key] for key in primary) for o in selected) and not any(
        all(o[key] == row[key] for key in primary) for o in remaining
    ):
        replacement = remaining[0]
        fields = (*primary, "canonical_url", "tool_id", "tool_name", "tool_version", "fact_key")
        assignments = ",".join(f"{key}=?" for key in fields)
        conn.execute(f"UPDATE evidence SET {assignments},acquired_at=? WHERE id=?",
                     (*(replacement[key] for key in fields), replacement["observed_at"], row["id"]))
    finish_split(conn, row["case_id"], row["scope"], row["id"], split_id, projected)
    conn.executemany("UPDATE evidence SET notice=? WHERE id=?", ((_NOTICE_CONSOLIDATED, eid) for eid in (row["id"], split_id)))
    conn.execute("UPDATE evidence SET updated_at=?,revision=revision+1 WHERE id=?", (timestamp, row["id"]))
    _log(conn, row["case_id"], row["id"], "split", timestamp, split_id)
    return _get(conn, row["case_id"], row["scope"], split_id)


def _save_uploads(conn, db, evidence_id, uploads, stored, observation_id=None):
    limit = TOTAL_LIMIT
    for upload in uploads:
        attachment_id = new_id()
        try:
            size, digest, media_type = store_original(db.root, attachment_id, upload.filename or "", upload.file, limit)
        except ValueError as exc:
            raise invalid(str(exc)) from exc
        stored.append(attachment_id)
        limit -= size
        conn.execute("""INSERT INTO attachment(id,evidence_id,name,size,sha256,created_at,media_type,observation_id)
                        VALUES (?,?,?,?,?,?,?,?)""",
                     (attachment_id, evidence_id, upload.filename, size, digest, now(), media_type, observation_id))


def _create(db, case_id, scope, payload, uploads):
    stored = []
    try:
        with db.transaction() as conn:
            require_case(conn, case_id)
            event_id = payload.event_id or new_id()
            replay = _replay(conn, case_id, scope, event_id)
            if replay:
                return _detail(conn, _get(conn, case_id, scope, replay))
            evidence_id = _ingest(conn, case_id=case_id, scope=scope, kind=payload.kind, title=payload.title,
                                  description=payload.description, url=payload.url, tool_id=payload.tool_id,
                                  tool_name=payload.tool_name, tool_version=payload.tool_version, execution_id=None,
                                  source=payload.source, data={}, original=None, event_id=event_id, confidence=payload.confidence)
            if uploads:
                observation_id = conn.execute("SELECT observation_id FROM evidence_event WHERE case_id=? AND scope=? AND event_id=?",
                                              (case_id, scope, event_id)).fetchone()[0]
                _save_uploads(conn, db, evidence_id, uploads, stored, observation_id)
            return _detail(conn, _get(conn, case_id, scope, evidence_id))
    except BaseException:
        remove_attachment_files(db.root, stored)
        raise




def _create_payload(raw) -> Create:
    try:
        return Create.model_validate(raw)
    except ValidationError as exc:
        raise invalid("Campos inválidos: " + ", ".join(".".join(map(str, err["loc"])) for err in exc.errors())) from exc


def _uploads(form):
    files = form.getlist("files")
    if any(not isinstance(file, UploadFile) for file in files):
        raise invalid("Se esperaban archivos adjuntos")
    return files


def _add_uploads(db, case_id, scope, evidence_id, uploads):
    if not uploads:
        raise invalid("Selecciona al menos un adjunto")
    stored = []
    try:
        with db.transaction() as conn:
            row = _get(conn, case_id, scope, evidence_id)
            observation_ids = conn.execute("SELECT id FROM observation WHERE evidence_id=? LIMIT 2", (evidence_id,)).fetchall()
            _save_uploads(conn, db, evidence_id, uploads, stored, observation_ids[0]["id"] if len(observation_ids) == 1 else None)
            _touch(conn, row, "attachment", now())
            return _detail(conn, _get(conn, case_id, scope, evidence_id))
    except BaseException:
        remove_attachment_files(db.root, stored)
        raise


def _attachment_record(conn, case_id, scope, evidence_id, attachment_id):
    row = conn.execute("""SELECT a.* FROM attachment a JOIN evidence e ON a.evidence_id=e.id WHERE a.id=?
                          AND e.id=? AND e.case_id=? AND e.scope=?""", (attachment_id, evidence_id, case_id, scope)).fetchone()
    if row is None:
        raise HTTPException(404, "Adjunto no encontrado")
    return row


def _original_chunks(stream):
    try:
        while block := stream.read(CHUNK_SIZE):
            yield block
    finally:
        stream.close()


def router(db: Database) -> APIRouter:
    api = APIRouter()

    @api.get(_BASE)
    def listing(case_id: str, scope: Scope = "people", state: ListState = "active", kind: str | None = None, q: str | None = None):
        with db.transaction() as conn:
            require_case(conn, case_id)
            return _list(conn, case_id, scope, state, kind, q)

    @api.post(_BASE, status_code=201)
    async def create(case_id: str, request: Request, scope: Scope = "people"):
        try:
            if request.headers.get("content-type", "").lower().startswith("multipart/form-data"):
                request = bounded_request(request)
                async with request.form(max_files=FILE_COUNT, max_fields=1, max_part_size=128 * 1024) as form:
                    raw = form.get("payload", "{}")
                    if not isinstance(raw, str):
                        raise invalid("El formulario necesita un campo payload")
                    payload = _create_payload(json.loads(raw))
                    return await run_in_threadpool(_create, db, case_id, scope, payload, _uploads(form))
            payload = _create_payload(await bounded_request(request, 128 * 1024).json())
        except (ValueError, UnicodeError) as exc:
            raise invalid("El formulario no es JSON válido") from exc
        return await run_in_threadpool(_create, db, case_id, scope, payload, [])

    @api.get(_BASE + "/{evidence_id}")
    def detail(case_id: str, evidence_id: str, scope: Scope = "people"):
        with db.transaction() as conn:
            return _detail(conn, _get(conn, case_id, scope, evidence_id))

    @api.patch(_BASE + "/{evidence_id}")
    def edit(case_id: str, evidence_id: str, payload: Edit, scope: Scope = "people"):
        with db.transaction() as conn:
            return _detail(conn, _amend(conn, _get(conn, case_id, scope, evidence_id), payload))

    @api.post(_BASE + "/{evidence_id}/state")
    def state_change(case_id: str, evidence_id: str, payload: Review, scope: Scope = "people"):
        with db.transaction() as conn:
            return _detail(conn, _review(conn, _get(conn, case_id, scope, evidence_id), payload))

    @api.post(_BASE + "/{evidence_id}/merge")
    def merge(case_id: str, evidence_id: str, payload: Merge, scope: Scope = "people"):
        with db.transaction() as conn:
            return _detail(conn, _combine(conn, _get(conn, case_id, scope, evidence_id), payload))

    @api.post(_BASE + "/{evidence_id}/split", status_code=201)
    def split(case_id: str, evidence_id: str, payload: Split, scope: Scope = "people"):
        with db.transaction() as conn:
            return _detail(conn, _split(conn, _get(conn, case_id, scope, evidence_id), payload))

    @api.delete(_BASE + "/{evidence_id}", status_code=204)
    def delete(case_id: str, evidence_id: str, scope: Scope = "people", confirm: bool = False):
        if not confirm:
            raise invalid("Confirma el borrado definitivo")
        with db.lock:
            with db.transaction() as conn:
                _get(conn, case_id, scope, evidence_id)
                ids = [row["id"] for row in conn.execute("SELECT id FROM attachment WHERE evidence_id=?", (evidence_id,))]
                _log(conn, case_id, evidence_id, "delete", now())
                conn.execute("DELETE FROM evidence WHERE id=?", (evidence_id,))
            remove_attachment_files(db.root, ids)
        return Response(status_code=204)

    @api.post(_BASE + "/{evidence_id}/attachments", status_code=201)
    async def attachments(case_id: str, evidence_id: str, request: Request, scope: Scope = "people"):
        async with bounded_request(request).form(max_files=FILE_COUNT, max_fields=0) as form:
            return await run_in_threadpool(_add_uploads, db, case_id, scope, evidence_id, _uploads(form))

    @api.delete(_BASE + "/{evidence_id}/attachments/{attachment_id}")
    def delete_attachment(case_id: str, evidence_id: str, attachment_id: str, scope: Scope = "people", confirm: bool = False):
        if not confirm:
            raise invalid("Confirma el borrado definitivo del adjunto")
        with db.lock:
            with db.transaction() as conn:
                row = _get(conn, case_id, scope, evidence_id)
                _attachment_record(conn, case_id, scope, evidence_id, attachment_id)
                conn.execute("DELETE FROM attachment WHERE id=?", (attachment_id,))
                _touch(conn, row, "attachment", now())
                updated = _detail(conn, _get(conn, case_id, scope, evidence_id))
            remove_attachment_files(db.root, [attachment_id])
        return updated

    @api.get(_BASE + "/{evidence_id}/attachments/{attachment_id}")
    def original(case_id: str, evidence_id: str, attachment_id: str, scope: Scope = "people", preview: bool = False):
        with db.transaction() as conn:
            row = _attachment_record(conn, case_id, scope, evidence_id, attachment_id)
            if preview and row["media_type"] not in SAFE_RASTER:
                raise HTTPException(415, "Solo las imágenes rasterizadas tienen vista previa")
            try:
                stream = open_verified_attachment(db.root, row)
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            disposition = "inline" if preview else "attachment"
            return StreamingResponse(_original_chunks(stream), media_type=row["media_type"] if preview else "application/octet-stream",
                                     headers={"Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(row['name'], safe='')}",
                                              "Content-Length": str(row["size"]), "Cache-Control": "no-store",
                                              "X-Content-Type-Options": "nosniff", "Content-Security-Policy": "default-src 'none'; sandbox"},
                                     background=BackgroundTask(stream.close))

    return api
