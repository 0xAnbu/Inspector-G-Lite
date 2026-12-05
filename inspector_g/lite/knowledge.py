"""The versioned catalog and methodology; SQLite stores only case progress."""

from pathlib import Path
from threading import RLock

from fastapi import APIRouter, HTTPException

from inspector_g.lite.db import Database, new_id, require_case
from inspector_g.lite.knowledge_documents import (
    MAX_BYTES, Catalog, Category, Document, Entry, Guidance, Methodology, Route, Scope,
    parse_json, render, revision, validated,
)


SCHEMA = """
CREATE TABLE IF NOT EXISTS methodology_progress (
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    scope TEXT NOT NULL CHECK (scope IN ('people', 'companies')),
    route_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    PRIMARY KEY (case_id, scope, route_id, step_id)
);
"""


def expected(body):
    value = body.get("revision")
    if not isinstance(value, str) or len(value) != 64:
        raise HTTPException(422, "Se necesita la revisión de la edición")
    return value


def fields(body, key, allowed):
    value = body.get(key)
    if not isinstance(value, dict) or set(value).difference(allowed):
        raise HTTPException(422, f"Campos no permitidos en {key}")
    return value


def find(rows, scope, identifier):
    record = next((row for row in rows if row.id == identifier and row.scope == scope), None)
    if record is None:
        raise HTTPException(404, "No existe en este ámbito")
    return record


def confirmed(body):
    if body.get("confirm") is not True:
        raise HTTPException(422, "Confirma esta operación para continuar")


def merge(row, changes):
    return validated(type(row), {**row.model_dump(), **changes})


def updated_document(document, **changes):
    return validated(type(document), {key: changes.get(key, getattr(document, key)) for key in type(document).model_fields})


def replacing(rows, replacements):
    return [replacements.get(row.id, row) for row in rows
            if row.id not in replacements or replacements[row.id] is not None]


def incoming(body):
    if "text" in body:
        text = body["text"]
        if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES:
            raise HTTPException(422, "Archivo JSON demasiado grande o no válido")
        try:
            return validated(Catalog, parse_json(text.encode("utf-8")))
        except (ValueError, RecursionError) as error:
            raise HTTPException(422, "El archivo no contiene un JSON válido o tiene claves duplicadas") from error
    return validated(Catalog, body.get("data"))


def import_changes(current, candidate):
    changes = []
    records = {}
    for key, group in (("categories", "category"), ("entries", "entry")):
        left = {record.id: record for record in getattr(current, key)}
        right = {record.id: record for record in getattr(candidate, key)}
        records[key] = (left, right)
        for identifier in sorted(left.keys() | right.keys()):
            previous, following = left.get(identifier), right.get(identifier)
            if previous == following:
                continue
            change = ("add" if previous is None else "delete" if following is None
                      else "scope_conflict" if previous.scope != following.scope else "update")
            values = {}
            if previous and following:
                before, after = previous.model_dump(), following.model_dump()
                values = {field: [value, after[field]] for field, value in before.items() if value != after[field]}
            changes.append({"key": f"{group}:{identifier}", "kind": group, "id": identifier, "change": change,
                            "name": (following or previous).name, "scope": (following or previous).scope,
                            "previous_scope": previous.scope if previous else None,
                            "values": values})
    return changes, records


def preview_token(current_revision, candidate):
    return revision(current_revision.encode("ascii") + render(candidate))


EDITABLE_ENTRY = set(Entry.model_fields) - {"id", "scope"}


class Knowledge:
    """Share one cache and lock between HTTP and local engine provenance lookups."""

    def __init__(self, directory: Path):
        self.lock = RLock()
        self.catalog_file = Document(directory / "tools.json", Catalog)
        self.methodology_file = Document(directory / "methodology.json", Methodology)

    def catalog(self) -> Catalog:
        with self.lock:
            return self.catalog_file.require()


def router(db: Database, directory: Path, *, knowledge: Knowledge | None = None) -> APIRouter:
    api = APIRouter(prefix="/api/knowledge")
    store = knowledge if knowledge is not None else Knowledge(directory)
    lock, catalog, methodology = store.lock, store.catalog_file, store.methodology_file
    pruned_revision = None

    def refresh_methodology():
        nonlocal pruned_revision
        snapshot = methodology.snapshot()
        if snapshot["error"] or snapshot["revision"] == pruned_revision:
            return snapshot
        # A Git pull or direct edit can remove steps just like the editor can.
        valid = {(route.scope, route.id, step.id) for route in snapshot["data"].routes for step in route.steps}
        with db.transaction() as conn:
            existing = {tuple(row) for row in conn.execute(
                "SELECT DISTINCT scope, route_id, step_id FROM methodology_progress")}
            conn.executemany("DELETE FROM methodology_progress WHERE scope=? AND route_id=? AND step_id=?", existing - valid)
        pruned_revision = snapshot["revision"]
        return snapshot

    @api.get("/catalog")
    def get_catalog():
        with lock:
            return catalog.snapshot()

    @api.get("/catalog/summary")
    def get_summary():
        with lock:
            snapshot = catalog.snapshot()
            document = snapshot["data"]
            scopes = {}
            if document is not None:
                for scope in ("people", "companies"):
                    entries = [entry for entry in document.entries if entry.scope == scope]
                    scopes[scope] = {
                        "active": sum(not entry.hidden and entry.status != "broken" for entry in entries),
                        "hidden": sum(entry.hidden or entry.status == "broken" for entry in entries),
                        "explicitly_hidden": sum(entry.hidden for entry in entries),
                        "working": sum(entry.status == "working" for entry in entries),
                        "broken": sum(entry.status == "broken" for entry in entries),
                        "unknown": sum(entry.status is None for entry in entries),
                        "total": len(entries),
                    }
            return {"revision": snapshot["revision"], "error": snapshot["error"], "scopes": scopes}

    @api.post("/catalog/import/preview")
    def preview_import(body: dict):
        candidate = incoming(body)
        with lock:
            current = catalog.require()
            changes, _ = import_changes(current, candidate)
            return {"revision": catalog.revision, "preview": preview_token(catalog.revision, candidate), "changes": changes}

    @api.post("/catalog/import")
    def apply_import(body: dict):
        candidate = incoming(body)
        version = expected(body)
        with lock:
            current = catalog.require(version)
            if body.get("preview") != preview_token(version, candidate):
                raise HTTPException(409, "Vuelve a generar la vista previa de este archivo")
            changes, records = import_changes(current, candidate)
            decisions = body.get("decisions")
            if not isinstance(decisions, dict) or decisions.keys() != {row["key"] for row in changes}:
                raise HTTPException(422, "Resuelve explícitamente todos los cambios de la vista previa")
            for change in changes:
                decision = decisions[change["key"]]
                allowed = "replace_scope" if change["change"] == "scope_conflict" else "apply"
                if decision == "keep":
                    continue
                if decision != allowed:
                    raise HTTPException(422, f"Decisión no válida para {change['id']}")
                left, right = records["categories" if change["kind"] == "category" else "entries"]
                identifier = change["id"]
                if identifier in right:
                    left[identifier] = right[identifier]
                else:
                    left.pop(identifier)
            return catalog.save(updated_document(current, **{key: list(left.values()) for key, (left, _) in records.items()}), version)

    @api.post("/catalog/{scope}/entries")
    def create_entry(scope: Scope, body: dict):
        version = expected(body)
        with lock:
            current = catalog.require(version)
            entry = validated(Entry, {**fields(body, "changes", EDITABLE_ENTRY), "id": new_id(), "scope": scope})
            return catalog.save(updated_document(current, entries=[*current.entries, entry]), version)

    @api.patch("/catalog/{scope}/entries/{entry_id}")
    def edit_entry(scope: Scope, entry_id: str, body: dict):
        version = expected(body)
        with lock:
            current = catalog.require(version)
            old = find(current.entries, scope, entry_id)
            entry = merge(old, fields(body, "changes", EDITABLE_ENTRY))
            return catalog.save(updated_document(current, entries=replacing(current.entries, {entry_id: entry})), version)

    @api.post("/catalog/{scope}/entries/bulk")
    def bulk_entries(scope: Scope, body: dict):
        version = expected(body)
        ids = body.get("ids")
        if not isinstance(ids, list) or not ids or not all(isinstance(item, str) for item in ids):
            raise HTTPException(422, "Selecciona al menos una herramienta")
        changes = fields(body, "changes", EDITABLE_ENTRY - {"name"})
        with lock:
            current = catalog.require(version)
            by_id = {entry.id: entry for entry in current.entries if entry.scope == scope}
            if not set(ids) <= by_id.keys():
                raise HTTPException(404, "Una herramienta seleccionada ya no existe en el ámbito")
            replacements = {key: merge(by_id[key], changes) for key in set(ids)}
            return catalog.save(updated_document(current, entries=replacing(current.entries, replacements)), version)

    @api.post("/catalog/{scope}/entries/{entry_id}/copy")
    def copy_entry(scope: Scope, entry_id: str, body: dict):
        version = expected(body)
        target = "companies" if scope == "people" else "people"
        with lock:
            current = catalog.require(version)
            old = find(current.entries, scope, entry_id)
            entry = merge(old, {"id": new_id(), "scope": target, "category_id": body.get("category_id")})
            return catalog.save(updated_document(current, entries=[*current.entries, entry]), version)

    @api.delete("/catalog/{scope}/entries/{entry_id}")
    def delete_entry(scope: Scope, entry_id: str, body: dict):
        confirmed(body)
        version = expected(body)
        with lock:
            current = catalog.require(version)
            find(current.entries, scope, entry_id)
            return catalog.save(updated_document(current, entries=replacing(current.entries, {entry_id: None})), version)

    @api.post("/catalog/{scope}/categories")
    def create_category(scope: Scope, body: dict):
        version = expected(body)
        with lock:
            current = catalog.require(version)
            category = validated(Category, {"id": new_id(), "scope": scope, "name": body.get("name")})
            return catalog.save(updated_document(current, categories=[*current.categories, category]), version)

    @api.patch("/catalog/{scope}/categories/{category_id}")
    def edit_category(scope: Scope, category_id: str, body: dict):
        version = expected(body)
        with lock:
            current = catalog.require(version)
            category = merge(find(current.categories, scope, category_id), {"name": body.get("name")})
            return catalog.save(updated_document(current, categories=replacing(current.categories, {category_id: category})), version)

    @api.delete("/catalog/{scope}/categories/{category_id}")
    def delete_category(scope: Scope, category_id: str, body: dict):
        confirmed(body)
        version = expected(body)
        with lock:
            current = catalog.require(version)
            find(current.categories, scope, category_id)
            occupied = [entry for entry in current.entries if entry.category_id == category_id]
            replacements = {}
            if occupied:
                target = body.get("reassign_to")
                if not isinstance(target, str) or target == category_id:
                    raise HTTPException(422, "Selecciona explícitamente otra categoría para estas herramientas")
                find(current.categories, scope, target)
                replacements = {entry.id: merge(entry, {"category_id": target}) for entry in occupied}
            return catalog.save(updated_document(current,
                categories=replacing(current.categories, {category_id: None}),
                entries=replacing(current.entries, replacements)), version)

    @api.get("/methodology")
    def get_methodology():
        with lock:
            return refresh_methodology()

    @api.put("/methodology/{scope}/guidance")
    def edit_guidance(scope: Scope, body: dict):
        version = expected(body)
        if "guidance" not in body:
            raise HTTPException(422, "Indica el texto de orientación")
        with lock:
            current = methodology.require(version)
            guidance = validated(Guidance, {**current.guidance.model_dump(), scope: body["guidance"]})
            return methodology.save(updated_document(current, guidance=guidance), version)

    def route_from_body(scope, body, old=None):
        draft = fields(body, "route", Route.model_fields)
        if draft.get("scope", scope) != scope or "id" in draft and (old is None or draft["id"] != old.id):
            raise HTTPException(422, "No se puede cambiar el ID o el ámbito de una ruta")
        old_steps = {step.id: step for step in old.steps} if old else {}
        draft_steps = draft.get("steps", [])
        if not isinstance(draft_steps, list) or len(draft_steps) > 500:
            raise HTTPException(422, "La lista de pasos no es válida")
        steps = []
        for step in draft_steps:
            if not isinstance(step, dict):
                raise HTTPException(422, "El paso no es válido")
            step_id = step.get("id")
            if "id" in step and (not isinstance(step_id, str) or step_id not in old_steps):
                raise HTTPException(422, "No se puede cambiar el ID de un paso")
            steps.append({**step, "id": step_id or new_id()})
        route = validated(Route, {**draft, "scope": scope, "id": old.id if old else new_id(), "steps": steps})
        previous_refs = {(step.id, tool.id) for step in old_steps.values() for tool in step.tools}
        new_refs = {tool.id for step in route.steps for tool in step.tools if (step.id, tool.id) not in previous_refs}
        if new_refs:
            tools = {entry.id for entry in catalog.require().entries if entry.scope == scope}
            if not new_refs <= tools:
                raise HTTPException(422, "Las nuevas herramientas deben pertenecer al mismo ámbito")
        return route

    @api.post("/methodology/{scope}/routes")
    def create_route(scope: Scope, body: dict):
        version = expected(body)
        with lock:
            current = methodology.require(version)
            route = route_from_body(scope, body)
            return methodology.save(updated_document(current, routes=[*current.routes, route]), version)

    @api.put("/methodology/{scope}/routes/{route_id}")
    def edit_route(scope: Scope, route_id: str, body: dict):
        version = expected(body)
        with lock:
            current = methodology.require(version)
            old = find(current.routes, scope, route_id)
            route = route_from_body(scope, body, old)
            routes = [route if row is old else row for row in current.routes]
            removed = {step.id for step in old.steps} - {step.id for step in route.steps}
            with db.transaction() as conn:
                conn.executemany("DELETE FROM methodology_progress WHERE scope=? AND route_id=? AND step_id=?",
                                 [(scope, route_id, step_id) for step_id in removed])
                return methodology.save(updated_document(current, routes=routes), version)

    @api.delete("/methodology/{scope}/routes/{route_id}")
    def delete_route(scope: Scope, route_id: str, body: dict):
        confirmed(body)
        version = expected(body)
        with lock:
            current = methodology.require(version)
            old = find(current.routes, scope, route_id)
            routes = [row for row in current.routes if row is not old]
            with db.transaction() as conn:
                conn.execute("DELETE FROM methodology_progress WHERE scope=? AND route_id=?", (scope, route_id))
                return methodology.save(updated_document(current, routes=routes), version)

    def progress(conn, document, case_id, scope):
        done = {(row[0], row[1]) for row in conn.execute(
            "SELECT route_id, step_id FROM methodology_progress WHERE case_id=? AND scope=?", (case_id, scope))}
        return {"routes": [{"id": route.id, "title": route.title, "total": len(route.steps),
                            "completed": [step.id for step in route.steps if (route.id, step.id) in done]}
                           for route in document.routes if route.scope == scope] if document else []}

    @api.get("/progress/{case_id}/{scope}")
    def get_progress(case_id: str, scope: Scope):
        with lock:
            snapshot = refresh_methodology()
            with db.transaction() as conn:
                require_case(conn, case_id)
                return progress(conn, snapshot["data"], case_id, scope)

    @api.put("/progress/{case_id}/{scope}/{route_id}/{step_id}")
    def set_progress(case_id: str, scope: Scope, route_id: str, step_id: str, body: dict):
        completed = body.get("completed")
        if not isinstance(completed, bool):
            raise HTTPException(422, "Indica si el paso está completado")
        with lock, db.transaction() as conn:
            require_case(conn, case_id)
            document = methodology.require()
            route = find(document.routes, scope, route_id)
            if not any(step.id == step_id for step in route.steps):
                raise HTTPException(404, "El paso no existe en esta ruta")
            values = (case_id, scope, route_id, step_id)
            if completed:
                conn.execute("INSERT OR IGNORE INTO methodology_progress VALUES (?,?,?,?)", values)
            else:
                conn.execute("DELETE FROM methodology_progress WHERE case_id=? AND scope=? AND route_id=? AND step_id=?", values)
            return progress(conn, document, case_id, scope)

    return api
