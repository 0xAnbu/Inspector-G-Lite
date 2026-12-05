from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3
from threading import RLock
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException

Scope = Literal['people', 'companies']
REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA = '''
CREATE TABLE IF NOT EXISTS cases (
    id TEXT PRIMARY KEY NOT NULL,
    name TEXT NOT NULL,
    scope TEXT NOT NULL CHECK(scope IN ('people','companies')),
    description TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS operation_settings (
    key TEXT PRIMARY KEY NOT NULL,
    value TEXT NOT NULL
);
'''


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='microseconds')


def new_id() -> str:
    return uuid4().hex


def require_case(conn: sqlite3.Connection, case_id: str) -> sqlite3.Row:
    case = conn.execute('SELECT * FROM cases WHERE id = ?', (case_id,)).fetchone()
    if case is None:
        raise HTTPException(404, 'Expediente no encontrado.')
    return case


class Database:
    """One writer for research and associated file operations; no catalog data."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        if self.root.is_relative_to(REPO_ROOT):
            raise ValueError('Los datos privados deben estar fuera del repositorio.')
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.root.stat().st_uid != os.getuid():
            raise PermissionError('La carpeta de datos debe pertenecer al usuario de Inspector-G.')
        self.root.chmod(0o700)
        self.lock = RLock()
        self.path = self.root / 'research.sqlite3'
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            os.fchmod(fd, 0o600)
        finally:
            os.close(fd)

    def initialize(self, *schemas: str) -> None:
        with self.transaction() as conn:
            conn.executescript('BEGIN IMMEDIATE;\n' + SCHEMA + '\n'.join(schemas) + '\nCOMMIT;')

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self.lock:
            conn = sqlite3.connect(self.path, isolation_level='IMMEDIATE', timeout=10)
            try:
                conn.row_factory = sqlite3.Row
                conn.execute('PRAGMA foreign_keys = ON')
                conn.execute('PRAGMA trusted_schema = OFF')
                with conn:
                    yield conn
            finally:
                conn.close()
