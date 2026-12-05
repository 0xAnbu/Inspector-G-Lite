"""Deterministic evidence projection and a small case-local store of graph edits."""

import hashlib
import ipaddress
import json
import re
from collections import defaultdict
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from starlette.responses import Response

from .db import Database, Scope, new_id, require_case
from .evidence_values import canonical_url, fold, invalid, serialized, text

SCHEMA = """
CREATE TABLE IF NOT EXISTS graph_element (
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    scope TEXT NOT NULL CHECK (scope IN ('people','companies')),
    id TEXT NOT NULL, category TEXT NOT NULL CHECK (category IN ('auto','node','edge','group')),
    label TEXT, kind TEXT, source_id TEXT, target_id TEXT, x REAL, y REAL,
    hidden INTEGER NOT NULL DEFAULT 0, review INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (case_id,id)
);
CREATE TABLE IF NOT EXISTS graph_support (
    case_id TEXT NOT NULL, element_id TEXT NOT NULL, evidence_id TEXT NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    PRIMARY KEY (case_id,element_id,evidence_id),
    FOREIGN KEY (case_id,element_id) REFERENCES graph_element(case_id,id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS graph_support_evidence ON graph_support(evidence_id);
CREATE TABLE IF NOT EXISTS graph_member (
    case_id TEXT NOT NULL, group_id TEXT NOT NULL, member_id TEXT NOT NULL,
    PRIMARY KEY (case_id,group_id,member_id), UNIQUE (case_id,member_id),
    FOREIGN KEY (case_id,group_id) REFERENCES graph_element(case_id,id) ON DELETE CASCADE
);
"""

_BASE = "/api/cases/{case_id}/graph"
Kind = Literal["evidence", "resource", "profile", "url", "alias", "person", "company", "email", "phone", "domain", "ip", "location", "document"]
_KINDS = set(Kind.__args__)
_TYPED_FIELDS = _KINDS - {"evidence", "url"}
_CONTEXTUAL = {"alias", "person", "company", "location", "document", "resource", "profile"}
_RELATIONS = {"observed_at": "Observado en", "referenced_by": "Referenciado por", "links_to": "Enlaza a"}


def _stable(prefix, parts):
    return prefix + hashlib.sha256(serialized(parts).encode()).hexdigest()


def _evidence_node(evidence_id):
    return f"e-{evidence_id}"


def _edge_id(source, target, label, relation=None):
    return _stable("a-", [source, target, relation or fold(label)])


def _node_id(scope, kind, value, context, namespace=None, identifier=None):
    if kind in {"profile", "resource", "url", "document"} and value.lower().startswith(("https://", "http://")):
        value = canonical_url(value)
        context = None
    elif kind in {"company", "person", "document", "resource", "profile"} and namespace and identifier:
        value, context = [namespace, identifier], None
    elif kind == "email":
        local, sep, domain = value.rpartition("@")
        if not (sep and local and domain) or any(c.isspace() for c in value):
            raise ValueError
        value = f"{local}@{domain.encode('idna').decode('ascii').lower()}"
        context = None
    elif kind == "domain":
        value = value.rstrip(".").encode("idna").decode("ascii").lower()
        if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", value):
            raise ValueError
        context = None
    elif kind == "ip":
        value, context = ipaddress.ip_address(value).compressed, None
    elif kind == "phone":
        candidate = re.sub(r"[ ().-]", "", value)
        if re.fullmatch(r"\+[1-9]\d{6,14}", candidate):
            value, context = candidate, None
    elif kind == "url":
        raise ValueError
    elif kind not in _CONTEXTUAL:
        raise ValueError
    return _stable("n-", [scope, kind, value, context])


def _support_state(support):
    if not support:
        return "unsupported"
    if any(entry[0] != "discarded" and entry[1] for entry in support.values()):
        return "conflict"
    if any(entry[0] == "validated" for entry in support.values()):
        return "validated"
    if any(entry[0] == "pending" for entry in support.values()):
        return "pending"
    return "discarded"


def _add_support(element, evidence, conflict=False):
    prior = element["support"].get(evidence["id"])
    element["support"][evidence["id"]] = (evidence["state"], conflict or bool(prior and prior[1]))


def _projection(conn, case_id, scope, id_map=None):
    remap = (id_map or {}).get
    evidence = {row["id"]: row for row in conn.execute("SELECT * FROM evidence WHERE case_id=? AND scope=? ORDER BY id", (case_id, scope))}
    nodes, edges = {}, {}
    slots = defaultdict(set)

    def node(node_id, kind, label, row, conflict=False):
        element = nodes.setdefault(node_id, {"id": node_id, "kind": kind, "label": label, "support": {}})
        _add_support(element, row, conflict)
        return node_id

    def resource(kind, value, context, row, conflict=False, namespace=None, identifier=None):
        if kind not in _KINDS or kind == "evidence" or not isinstance(value, str) or not value.strip() or len(value) > 4000:
            return None
        value = value.strip()
        try:
            return node(_node_id(scope, kind, value, context, namespace, identifier), kind, value, row, conflict)
        except (HTTPException, ValueError, UnicodeError, TypeError):
            return None

    def connection(source, target, label, row, *, relation=None, conflict=False):
        if not source or not target or source == target:
            return None
        edge_id = _edge_id(source, target, label, relation)
        element = edges.setdefault(edge_id, {"id": edge_id, "kind": relation or "relationship", "label": label,
                                             "source_id": source, "target_id": target, "support": {}})
        _add_support(element, row, conflict)
        return edge_id

    def source_link(node_id, source, resource_url, row, context):
        if source and source.lower().startswith(("https://", "http://")):
            try:
                url = canonical_url(source)
            except HTTPException:
                return
            if url != resource_url:
                connection(node_id, resource("url", url, context, row), _RELATIONS["referenced_by"], row,
                           relation="referenced_by")

    for row in evidence.values():
        node_id = node(_evidence_node(remap(row["id"], row["id"])), "evidence", row["title"], row)
        if row["canonical_url"]:
            k = row["kind"] if row["kind"] in {"profile", "resource", "document"} else "url"
            connection(node_id, resource(k, row["canonical_url"], row["id"], row), _RELATIONS["observed_at"], row,
                       relation="observed_at")
        source_link(node_id, row["source"], row["canonical_url"], row, row["id"])

    for obs in conn.execute("""SELECT o.* FROM observation o JOIN evidence e ON e.id=o.evidence_id
                                WHERE e.case_id=? AND e.scope=? ORDER BY o.observed_at,o.id""", (case_id, scope)):
        row = evidence[obs["evidence_id"]]
        node_id = _evidence_node(remap(row["id"], row["id"]))
        url = obs["graph_url"]
        context = [remap(obs["id"], obs["id"]), url]
        data = json.loads(obs["data"])
        conflict = data.get("conflict") is True or data.get("contradicts") is True
        if url:
            k = obs["kind"] if obs["kind"] in {"profile", "resource", "document"} else "url"
            connection(node_id, resource(k, url, context, row, conflict), _RELATIONS["observed_at"], row,
                       relation="observed_at", conflict=conflict)
        source_link(node_id, obs["graph_source"], url, row, context)
        explicit = data.get("entities")
        by_key = {}

        def descriptor(spec, occurrence):
            if isinstance(spec, str):
                return by_key.get(spec)
            if not isinstance(spec, dict):
                return None
            kind, value, namespace, identifier = (spec.get(key) for key in ("kind", "value", "namespace", "identifier"))
            if not isinstance(kind, str):
                return None
            # Anonymous names are observations, not identities, even within a structured result.
            scoped = [*context, occurrence] if kind in {"person", "company"} else context
            return resource(kind, value, scoped, row, conflict, namespace if isinstance(namespace, str) else None,
                            identifier if isinstance(identifier, str) else None)

        for key in sorted(_TYPED_FIELDS & data.keys()):
            values = data[key] if isinstance(data[key], list) else [data[key]]
            for i, value in enumerate(values):
                target = descriptor({"kind": key, "value": value} if isinstance(value, str) else {**value, "kind": key}
                                    if isinstance(value, dict) else None, [key, i])
                connection(node_id, target, _RELATIONS["referenced_by"], row, relation="referenced_by", conflict=conflict)
        if data.get("fact_type") == "phone_numbering":
            target = resource("phone", data.get("resource_id"), context, row)
            connection(node_id, target, _RELATIONS["referenced_by"], row, relation="referenced_by", conflict=conflict)
        if data.get("fact_type") == "file_metadata" and isinstance(data.get("resource_id"), str):
            target = resource("document", obs["title"], context, row, namespace="SHA-256", identifier=data["resource_id"])
            connection(node_id, target, _RELATIONS["referenced_by"], row, relation="referenced_by", conflict=conflict)
        if isinstance(explicit, list):
            for i, spec in enumerate(explicit):
                target = descriptor(spec, ["entity", i])
                if target and isinstance(spec, dict) and isinstance(spec.get("key"), str):
                    by_key[spec["key"]] = target
                connection(node_id, target, _RELATIONS["referenced_by"], row, relation="referenced_by", conflict=conflict)
        relationships = data.get("relationships", data.get("relations"))
        if not isinstance(relationships, list):
            continue
        for i, spec in enumerate(relationships):
            if not isinstance(spec, dict) or not isinstance(spec.get("label"), str) or not (label := spec["label"].strip()[:300]):
                continue
            source = descriptor(spec.get("source"), ["relation", i, "source"])
            target = descriptor(spec.get("target"), ["relation", i, "target"])
            relation_conflict = conflict or spec.get("conflict") is True or spec.get("negated") is True
            edge_id = connection(source, target, label, row, conflict=relation_conflict)
            # Different explicitly asserted values for the same single-valued predicate conflict.
            predicate = spec.get("predicate")
            if edge_id and spec.get("single_valued") is True and isinstance(predicate, str) and predicate:
                slots[(source, fold(predicate))].add(edge_id)
    for related in slots.values():
        active_values = {edges[edge_id]["target_id"] for edge_id in related
                         if _support_state(edges[edge_id]["support"]) != "discarded"}
        if len(active_values) > 1:
            for edge_id in related:
                edge = edges[edge_id]
                for key, (state, _) in edge["support"].items():
                    edge["support"][key] = (state, True)
    return nodes, edges, evidence


def projection_id_map(conn, case_id: str, ids: dict[str, str]) -> dict[str, str]:
    """Rebase projected element IDs for a copy of the source case with remapped row IDs."""
    result = {}
    for scope in ("people", "companies"):
        before = _projection(conn, case_id, scope)
        after = _projection(conn, case_id, scope, ids)
        for old, new in zip(before[:2], after[:2], strict=True):
            # Projection traverses the same source rows in the same order; only ID inputs differ.
            result.update(zip(old, new, strict=True))
    return result


def _stored(conn, case_id, scope):
    edits = {row["id"]: row for row in conn.execute("SELECT * FROM graph_element WHERE case_id=? AND scope=? ORDER BY id", (case_id, scope))}
    supports, members = defaultdict(list), defaultdict(list)
    for row in conn.execute("SELECT element_id,evidence_id FROM graph_support WHERE case_id=? ORDER BY evidence_id", (case_id,)):
        supports[row["element_id"]].append(row["evidence_id"])
    for row in conn.execute("SELECT group_id,member_id FROM graph_member WHERE case_id=? ORDER BY member_id", (case_id,)):
        members[row["group_id"]].append(row["member_id"])
    return edits, supports, members


def _with_edit(element, edit):
    element["manual"] = bool(edit and edit["category"] != "auto")
    element["hidden"] = bool(edit and edit["hidden"])
    element["review"] = bool(edit and edit["review"])
    if edit:
        if edit["label"] is not None:
            element["label"] = edit["label"]
        if edit["kind"] is not None:
            element["kind"] = edit["kind"]
        if edit["x"] is not None and edit["y"] is not None:
            element["position"] = {"x": edit["x"], "y": edit["y"]}
    return element


def _view(conn, case_id, scope, *, show_discarded=False, show_hidden=False):
    nodes, edges, evidence = _projection(conn, case_id, scope)
    edits, support_ids, members = _stored(conn, case_id, scope)
    orphaned = []
    for edit in edits.values():
        item_id, category = edit["id"], edit["category"]
        if category == "auto":
            if item_id not in nodes and item_id not in edges:
                orphaned.append({"id": item_id, "label": edit["label"], "kind": edit["kind"], "hidden": bool(edit["hidden"])})
            continue
        if category == "group":
            continue
        item = {"id": item_id, "support": {key: (evidence[key]["state"], False) for key in support_ids[item_id] if key in evidence},
                "label": edit["label"], "kind": edit["kind"]}
        if category == "edge":
            item.update(source_id=edit["source_id"], target_id=edit["target_id"],
                        original_source_id=edit["source_id"], original_target_id=edit["target_id"])
            edges[item_id] = item
        else:
            nodes[item_id] = item
    for item in [*nodes.values(), *edges.values()]:
        _with_edit(item, edits.get(item["id"]))

    def presented(item, *, unsustained=False):
        support = item["support"]
        state = "unsupported" if unsustained else _support_state(support)
        if item["manual"] and item["kind"] != "group":
            state = "pending" if state == "validated" else "unsupported" if state == "discarded" else state
        item["state"] = state
        item["scope"] = scope
        item["support_ids"] = sorted(key for key, (status, _) in support.items() if status != "discarded" or show_discarded)
        return ((not item["hidden"] or show_hidden) and (state != "unsupported" or show_hidden)
                and (state != "discarded" or show_discarded))

    allowed = {key for key, node in nodes.items() if presented(node)}
    grouped_into = {}
    for group_id, entries in members.items():
        if group_id not in edits:
            continue
        edit = edits[group_id]
        shown = [nodes[key] for key in entries if key in allowed and not nodes[key]["hidden"]]
        group_support = {}
        for item in shown:
            for key, support in item["support"].items():
                old = group_support.get(key)
                group_support[key] = (support[0], support[1] or bool(old and old[1]))
        group = _with_edit({"id": group_id, "kind": "group", "label": edit["label"],
                            "member_ids": entries, "support": group_support}, edit)
        group["review"] = len(entries) < 2 or any(member not in nodes for member in entries)
        if presented(group, unsustained=not shown):
            nodes[group_id] = group
            allowed.add(group_id)
            if not group["hidden"]:
                grouped_into.update((item["id"], group_id) for item in shown)
    results = []
    for edge in edges.values():
        missing = edge["source_id"] not in nodes or edge["target_id"] not in nodes
        if not presented(edge, unsustained=edge["manual"] and missing):
            continue
        if (edge["source_id"] not in allowed or edge["target_id"] not in allowed) and not (show_hidden and edge["manual"]):
            continue
        edge["source_id"] = grouped_into.get(edge["source_id"], edge["source_id"])
        edge["target_id"] = grouped_into.get(edge["target_id"], edge["target_id"])
        if edge["source_id"] == edge["target_id"]:
            continue
        results.append(edge)
    return {"nodes": [{key: value for key, value in nodes[item_id].items() if key != "support"}
                      for item_id in sorted(allowed - grouped_into.keys())],
            "edges": [{key: value for key, value in item.items() if key != "support"}
                      for item in sorted(results, key=lambda e: e["id"])], "orphaned": orphaned}


def begin_merge(conn, case_id, scope, evidence_ids):
    """Keep support references before the old evidence rows are removed."""
    before = _projection(conn, case_id, scope)
    for old, new in evidence_ids.items():
        conn.execute("""INSERT OR IGNORE INTO graph_support(case_id,element_id,evidence_id)
                        SELECT case_id,element_id,? FROM graph_support WHERE case_id=? AND evidence_id=?""", (new, case_id, old))
    return before


def finish_merge(conn, case_id, scope, evidence_ids, before):
    """Move only unambiguous corrections; competing corrections remain reviewable."""
    old_nodes, old_edges, _ = before
    new_nodes, new_edges, _ = _projection(conn, case_id, scope)
    remap = {_evidence_node(old): _evidence_node(new) for old, new in evidence_ids.items()}
    # Context-specific aliases can transfer when their exact kind/label has one surviving counterpart.
    candidates = defaultdict(list)
    for node in new_nodes.values():
        candidates[node["kind"], node["label"]].append(node)
    for node in old_nodes.values():
        if node["id"] in new_nodes or node["id"] in remap or not node["support"].keys() <= evidence_ids.keys():
            continue
        options = [n for n in candidates[node["kind"], node["label"]]
                   if n["support"].keys() == {evidence_ids[old] for old in node["support"]}]
        # Equal labels do not establish identity for people, companies or aliases.
        if node["kind"] not in {"person", "company", "alias"} and len(options) == 1:
            remap[node["id"]] = options[0]["id"]
    edit_remap = dict(remap)
    for edge in old_edges.values():
        if edge["id"] in new_edges:
            continue
        source = remap.get(edge["source_id"], edge["source_id"])
        target = remap.get(edge["target_id"], edge["target_id"])
        relation = edge["kind"] if edge["kind"] in _RELATIONS else None
        candidate = _edge_id(source, target, edge["label"], relation)
        if candidate in new_edges:
            edit_remap[edge["id"]] = candidate
    destination_count = defaultdict(int)
    for destination in edit_remap.values():
        destination_count[destination] += 1
    for old, new in edit_remap.items():
        if destination_count[new] != 1:
            continue
        conn.execute("UPDATE OR IGNORE graph_element SET id=? WHERE case_id=? AND id=? AND category='auto'", (new, case_id, old))
    for old, new in remap.items():
        conn.execute("UPDATE OR IGNORE graph_member SET member_id=? WHERE case_id=? AND member_id=?", (new, case_id, old))
        for endpoint in ("source_id", "target_id"):
            conn.execute(f"UPDATE graph_element SET {endpoint}=? WHERE case_id=? AND {endpoint}=? AND category='edge'",
                         (new, case_id, old))


def begin_split(conn, case_id, scope):
    return _projection(conn, case_id, scope)[1]


def finish_split(conn, case_id, scope, original_id, split_id, old_edges):
    _, new_edges, _ = _projection(conn, case_id, scope)
    original, created = _evidence_node(original_id), _evidence_node(split_id)
    for edge in old_edges.values():
        if edge["id"] in new_edges:
            continue
        relation = edge["kind"] if edge["kind"] in _RELATIONS else None
        source = created if edge["source_id"] == original else edge["source_id"]
        target = created if edge["target_id"] == original else edge["target_id"]
        candidate = _edge_id(source, target, edge["label"], relation)
        if candidate in new_edges:
            conn.execute("UPDATE OR IGNORE graph_element SET id=? WHERE case_id=? AND id=? AND category='auto'",
                         (candidate, case_id, edge["id"]))
    # A support chosen manually needs review when its original changes composition.
    conn.execute("""UPDATE graph_element SET review=1 WHERE case_id=? AND id IN
                    (SELECT element_id FROM graph_support WHERE case_id=? AND evidence_id=?)""",
                 (case_id, case_id, original_id))


class _Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


Coordinate = Annotated[float, Field(ge=-1_000_000, le=1_000_000, allow_inf_nan=False)]
Supports = Annotated[list[str], Field(min_length=1, max_length=100)]


class Position(_Input):
    x: Coordinate
    y: Coordinate


class Node(_Input):
    kind: Kind
    label: str
    support_ids: Supports
    position: Position | None = None


class Edge(_Input):
    source_id: str
    target_id: str
    label: str
    support_ids: Supports


class Edit(_Input):
    kind: Kind | None = None
    label: str | None = None
    position: Position | None = None
    hidden: bool | None = None
    support_ids: Supports | None = None
    source_id: str | None = None
    target_id: str | None = None


class Group(_Input):
    label: str
    member_ids: list[str] = Field(min_length=2, max_length=50)


class Positions(_Input):
    confirm: bool


def _label(label):
    return text(label, limit=300, required=True)


def _add_support_rows(conn, case_id, scope, element_id, support_ids):
    support_ids = set(support_ids)
    conn.execute("DELETE FROM graph_support WHERE case_id=? AND element_id=?", (case_id, element_id))
    for evidence_id in support_ids:
        evidence = conn.execute("SELECT state FROM evidence WHERE id=? AND case_id=? AND scope=?", (evidence_id, case_id, scope)).fetchone()
        if not evidence or evidence["state"] == "discarded":
            raise invalid("El soporte debe ser evidencia activa de este expediente")
        conn.execute("INSERT INTO graph_support(case_id,element_id,evidence_id) VALUES (?,?,?)", (case_id, element_id, evidence_id))


def _node_exists(conn, case_id, scope, projection, element_id):
    if element_id in projection:
        return True
    return conn.execute("""SELECT 1 FROM graph_element WHERE case_id=? AND scope=? AND id=? AND category='node'""",
                        (case_id, scope, element_id)).fetchone() is not None


def _endpoints(conn, case_id, scope, nodes, source, target):
    if source == target or any(not _node_exists(conn, case_id, scope, nodes, endpoint) for endpoint in (source, target)):
        raise invalid("Selecciona dos nodos distintos de este expediente")


def router(db: Database) -> APIRouter:
    api = APIRouter()

    @api.get(_BASE)
    def projection(case_id: str, scope: Scope = "people", show_discarded: bool = False, show_hidden: bool = False):
        with db.transaction() as conn:
            require_case(conn, case_id)
            return _view(conn, case_id, scope, show_discarded=show_discarded, show_hidden=show_hidden)

    @api.post(_BASE + "/nodes", status_code=201)
    def create_node(case_id: str, payload: Node, scope: Scope = "people"):
        with db.transaction() as conn:
            require_case(conn, case_id)
            item_id = "m-" + new_id()
            x, y = (payload.position.x, payload.position.y) if payload.position else (None, None)
            conn.execute("INSERT INTO graph_element(case_id,scope,id,category,kind,label,x,y) VALUES (?,?,?,'node',?,?,?,?)",
                         (case_id, scope, item_id, payload.kind, _label(payload.label), x, y))
            _add_support_rows(conn, case_id, scope, item_id, payload.support_ids)
            return {"id": item_id}

    @api.post(_BASE + "/edges", status_code=201)
    def create_edge(case_id: str, payload: Edge, scope: Scope = "people"):
        with db.transaction() as conn:
            require_case(conn, case_id)
            nodes, _, _ = _projection(conn, case_id, scope)
            _endpoints(conn, case_id, scope, nodes, payload.source_id, payload.target_id)
            item_id = "m-" + new_id()
            conn.execute("""INSERT INTO graph_element(case_id,scope,id,category,label,source_id,target_id,kind)
                            VALUES (?,?,?,'edge',?,?,?,'relationship')""",
                         (case_id, scope, item_id, _label(payload.label), payload.source_id, payload.target_id))
            _add_support_rows(conn, case_id, scope, item_id, payload.support_ids)
            return {"id": item_id}

    @api.patch(_BASE + "/elements/{element_id}")
    def edit(case_id: str, element_id: str, payload: Edit, scope: Scope = "people"):
        with db.transaction() as conn:
            require_case(conn, case_id)
            nodes, edges, _ = _projection(conn, case_id, scope)
            row = conn.execute("SELECT * FROM graph_element WHERE case_id=? AND scope=? AND id=?", (case_id, scope, element_id)).fetchone()
            if row is None:
                if element_id not in nodes and element_id not in edges:
                    raise HTTPException(404, "Elemento no encontrado")
                conn.execute("INSERT INTO graph_element(case_id,scope,id,category) VALUES (?,?,?,'auto')", (case_id, scope, element_id))
                row = conn.execute("SELECT * FROM graph_element WHERE case_id=? AND id=?", (case_id, element_id)).fetchone()
            changes = payload.model_dump(exclude_unset=True)
            if "kind" in changes and (element_id in edges or row["category"] in {"edge", "group"}):
                raise invalid("Solo se corrige el tipo de un nodo")
            if "label" in changes:
                changes["label"] = _label(changes["label"]) if (row["category"] != "auto" or changes["label"] is not None) else None
            if "hidden" in changes:
                changes["hidden"] = bool(changes["hidden"])
            if "position" in changes:
                if element_id in edges or row["category"] == "edge":
                    raise invalid("Solo se puede posicionar un nodo")
                changes.pop("position")
                changes["x"] = payload.position.x if payload.position else None
                changes["y"] = payload.position.y if payload.position else None
            if "source_id" in changes or "target_id" in changes:
                if row["category"] != "edge":
                    raise invalid("Solo se cambian extremos de una relación manual")
                _endpoints(conn, case_id, scope, nodes, changes.get("source_id", row["source_id"]), changes.get("target_id", row["target_id"]))
            if "support_ids" in changes:
                if row["category"] not in {"node", "edge"} or not payload.support_ids:
                    raise invalid("El soporte se selecciona para nodos y relaciones manuales")
                _add_support_rows(conn, case_id, scope, element_id, changes.pop("support_ids"))
                changes["review"] = 0
            if changes:
                fields = ",".join(f"{key}=?" for key in changes)
                conn.execute(f"UPDATE graph_element SET {fields} WHERE case_id=? AND id=?", (*changes.values(), case_id, element_id))
            conn.execute("""DELETE FROM graph_element WHERE case_id=? AND id=? AND category='auto' AND
                            label IS NULL AND kind IS NULL AND x IS NULL AND y IS NULL AND hidden=0""", (case_id, element_id))
        return {"id": element_id}

    @api.delete(_BASE + "/elements/{element_id}", status_code=204)
    def delete(case_id: str, element_id: str, scope: Scope = "people"):
        with db.transaction() as conn:
            require_case(conn, case_id)
            row = conn.execute("SELECT * FROM graph_element WHERE case_id=? AND scope=? AND id=?", (case_id, scope, element_id)).fetchone()
            if not row or row["category"] == "group":
                raise HTTPException(404, "No existe una edición ni elemento manual con ese identificador")
            conn.execute("DELETE FROM graph_element WHERE case_id=? AND id=?", (case_id, element_id))
            if row["category"] == "node":
                conn.execute("DELETE FROM graph_element WHERE case_id=? AND category='edge' AND (source_id=? OR target_id=?)",
                             (case_id, element_id, element_id))
                conn.execute("DELETE FROM graph_member WHERE case_id=? AND member_id=?", (case_id, element_id))
        return Response(status_code=204)

    @api.post(_BASE + "/groups", status_code=201)
    def create_group(case_id: str, payload: Group, scope: Scope = "people"):
        with db.transaction() as conn:
            require_case(conn, case_id)
            members = set(payload.member_ids)
            nodes, _, _ = _projection(conn, case_id, scope)
            if len(members) < 2 or any(not _node_exists(conn, case_id, scope, nodes, key) for key in members):
                raise invalid("Selecciona dos o más nodos distintos del expediente")
            used = {row[0] for row in conn.execute("SELECT member_id FROM graph_member WHERE case_id=?", (case_id,))}
            if members & used:
                raise HTTPException(409, "Separa el grupo existente antes de reagrupar sus nodos")
            item_id = "g-" + new_id()
            conn.execute("INSERT INTO graph_element(case_id,scope,id,category,label) VALUES (?,?,?,'group',?)",
                         (case_id, scope, item_id, _label(payload.label)))
            conn.executemany("INSERT INTO graph_member(case_id,group_id,member_id) VALUES (?,?,?)",
                             ((case_id, item_id, key) for key in members))
            return {"id": item_id}

    @api.delete(_BASE + "/groups/{group_id}", status_code=204)
    def split_group(case_id: str, group_id: str, scope: Scope = "people"):
        with db.transaction() as conn:
            require_case(conn, case_id)
            conn.execute("DELETE FROM graph_element WHERE case_id=? AND scope=? AND id=? AND category='group'", (case_id, scope, group_id))
        return Response(status_code=204)

    @api.post(_BASE + "/layout", status_code=204)
    def reset_positions(case_id: str, payload: Positions, scope: Scope = "people"):
        if not payload.confirm:
            raise invalid("Confirma el restablecimiento de las posiciones")
        with db.transaction() as conn:
            require_case(conn, case_id)
            conn.execute("UPDATE graph_element SET x=NULL,y=NULL WHERE case_id=? AND scope=? AND x IS NOT NULL", (case_id, scope))
            conn.execute("""DELETE FROM graph_element WHERE case_id=? AND scope=? AND category='auto'
                            AND label IS NULL AND kind IS NULL AND hidden=0""", (case_id, scope))
        return Response(status_code=204)

    return api
