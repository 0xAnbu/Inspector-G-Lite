from collections.abc import Callable
import sqlite3
from typing import Annotated

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .db import Database, Scope, new_id, now, require_case

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Description = Annotated[str, StringConstraints(max_length=8_000)]
Notes = Annotated[str, StringConstraints(max_length=100_000)]


class NewCase(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Name
    scope: Scope
    description: Description = ''


class EditCase(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Name | None = None
    description: Description | None = None
    notes: Notes | None = None


class ActiveCase(BaseModel):
    id: str = Field(min_length=32, max_length=32, pattern=r'^[a-f0-9]{32}$')


def _set_active(conn: sqlite3.Connection, case_id: str) -> None:
    conn.execute("INSERT INTO operation_settings VALUES ('active_case', ?) "
                 'ON CONFLICT(key) DO UPDATE SET value = excluded.value', (case_id,))


def router(db: Database, delete_case: Callable[[str], None],
           on_created: Callable[[sqlite3.Connection, sqlite3.Row], None] | None = None) -> APIRouter:
    api = APIRouter(prefix='/api')

    @api.get('/cases')
    def list_cases():
        with db.transaction() as conn:
            cases = [dict(row) for row in conn.execute('SELECT * FROM cases ORDER BY created_at DESC, id')]
            active = conn.execute("SELECT cases.id FROM operation_settings JOIN cases ON cases.id = value "
                                  "WHERE key = 'active_case'").fetchone()
            return {'cases': cases, 'active_id': active['id'] if active else (cases[0]['id'] if cases else None)}

    @api.post('/cases', status_code=201)
    def create_case(payload: NewCase):
        case_id, date = new_id(), now()
        with db.transaction() as conn:
            conn.execute('INSERT INTO cases (id, name, scope, description, created_at, updated_at) '
                         'VALUES (?, ?, ?, ?, ?, ?)',
                         (case_id, payload.name, payload.scope, payload.description, date, date))
            _set_active(conn, case_id)
            case = require_case(conn, case_id)
            if on_created is not None:
                on_created(conn, case)
            return dict(case)

    @api.put('/active-case', status_code=204)
    def select_case(payload: ActiveCase):
        with db.transaction() as conn:
            require_case(conn, payload.id)
            _set_active(conn, payload.id)
        return Response(status_code=204)

    @api.get('/cases/{case_id}')
    def get_case(case_id: str):
        with db.transaction() as conn:
            return dict(require_case(conn, case_id))

    @api.patch('/cases/{case_id}')
    def edit_case(case_id: str, payload: EditCase):
        with db.transaction() as conn:
            row = require_case(conn, case_id)
            conn.execute('UPDATE cases SET name=?, description=?, notes=?, updated_at=? WHERE id=?', (
                row['name'] if payload.name is None else payload.name,
                row['description'] if payload.description is None else payload.description,
                row['notes'] if payload.notes is None else payload.notes,
                now(), case_id))
            return dict(require_case(conn, case_id))

    @api.delete('/cases/{case_id}', status_code=204)
    def remove_case(case_id: str, confirm: bool = False):
        if not confirm:
            raise HTTPException(422, 'Confirma la eliminación definitiva del expediente.')
        delete_case(case_id)
        return Response(status_code=204)

    return api
