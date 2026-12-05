from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sqlite3
from threading import Event
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from fastapi.responses import StreamingResponse
from starlette.background import BackgroundTask
from time import monotonic
from urllib.parse import quote, urlsplit
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from . import engines
from .db import Database, Scope, new_id, now, require_case
from .evidence_files import FILE_LIMIT, open_verified_attachment, remove_attachment_files, store_original, verified_attachment
from .inputs import TYPES, valid_input
from .sandbox import Sandbox

SCHEMA = '''
CREATE TABLE IF NOT EXISTS execution_input (
    id TEXT PRIMARY KEY NOT NULL,
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    media_type TEXT NOT NULL,
    size INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(case_id, sha256)
);
CREATE TABLE IF NOT EXISTS execution (
    id TEXT PRIMARY KEY NOT NULL,
    case_id TEXT NOT NULL REFERENCES cases(id) ON DELETE CASCADE,
    scope TEXT NOT NULL CHECK(scope IN ('people','companies')),
    tool_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    tool_version TEXT NOT NULL,
    adapter_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    input TEXT NOT NULL,
    input_file TEXT REFERENCES execution_input(id) ON DELETE CASCADE,
    params TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('pending','running','completed','no_results','partial','failed','cancelled','timeout','interrupted')),
    created_at TEXT NOT NULL,
    started_at TEXT,
    ended_at TEXT,
    error TEXT,
    request_id TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    UNIQUE(case_id, request_id, adapter_id)
);
CREATE INDEX IF NOT EXISTS execution_timeline ON execution(case_id, scope, created_at DESC);
'''
ACTIVE = ('pending', 'running')
MAX_QUEUED = 32
LABELS = {'e164': 'Formato E.164', 'international': 'Formato internacional', 'country': 'País de numeración',
          'country_code': 'Prefijo', 'line_type': 'Tipo de línea', 'time_zones': 'Zonas horarias',
          'File:FileType': 'Tipo de archivo', 'File:MIMEType': 'Tipo MIME', 'File:ImageWidth': 'Anchura',
          'File:ImageHeight': 'Altura', 'ExifIFD:DateTimeOriginal': 'Fecha original (EXIF)',
          'ExifIFD:CreateDate': 'Fecha de creación (EXIF)', 'PDF:PageCount': 'Páginas', 'PDF:PDFVersion': 'Versión PDF'}
TOOL_ERRORS = {
    'cancelled': 'Cancelada por el investigador.',
    'timeout': 'El motor agotó su tiempo máximo.',
    'output_limit': 'La salida superó el límite permitido.',
    'interrupted': 'El servicio se detuvo durante la ejecución.',
    'invalid_output': 'El motor no devolvió un resultado interpretable.',
    'exit_status': 'El motor terminó con un error técnico.',
    'file': 'El archivo original no está disponible o no coincide con su huella.',
    'persistence': 'No se pudo guardar el resultado en el expediente.',
    'credentials': 'Faltan las credenciales del motor; configúralas en Herramientas locales.',
    'blocked': 'El buscador pidió verificación (captcha) o limitó las consultas; no se reintenta. '
               'Búsqueda web vuelve a estar disponible en 30 minutos.',
}
# After a search engine challenge, web search is not offered again for this long (never bypassed).
SEARCH_COOLDOWN = 30 * 60
ToolKey = Annotated[str, StringConstraints(pattern=r'^[a-z][a-z0-9_-]{0,40}$')]


class Batch(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scope: Scope
    kind: str = Field(max_length=32)
    value: str = Field(min_length=1, max_length=2048)
    context: str | None = Field(default=None, max_length=100)
    tool_ids: list[ToolKey] = Field(min_length=1, max_length=11)
    request_id: str = Field(pattern=r'^[0-9a-f]{32}$')


def _type(data: bytes) -> str | None:
    if data.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data.startswith((b'GIF87a', b'GIF89a')):
        return 'image/gif'
    if data.startswith((b'II*\0', b'MM\0*')):
        return 'image/tiff'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return 'image/webp'
    if data.startswith(b'%PDF-'):
        return 'application/pdf'
    return None


def active_runs(conn: sqlite3.Connection, case_id: str | None = None):
    return conn.execute("SELECT 1 FROM execution WHERE state IN ('pending','running') "
                        'AND (? IS NULL OR case_id = ?) LIMIT 1', (case_id, case_id)).fetchone() is not None


def file_ids(conn: sqlite3.Connection, case_id: str) -> list[str]:
    return [row[0] for row in conn.execute('SELECT id FROM execution_input WHERE case_id=?', (case_id,))]


def _view(row: sqlite3.Row) -> dict:
    out = dict(row)
    for key in ('request_hash', 'request_id', 'input_file'):
        out.pop(key)
    out['params'] = json.loads(out['params'])
    return out


class Runner:
    def __init__(self, db: Database, sandbox: Sandbox, ingest: Callable,
                 tool_ids: Callable[[Scope, list[str]], dict[str, str]],
                 concurrency: int = 2, credentials=None, preferences=None):
        self.db = db
        self.sandbox = sandbox
        self.ingest = ingest
        self.tool_ids = tool_ids
        self.credentials = credentials
        self.preferences = preferences
        self.search_blocked_until = 0.0
        self.concurrency = concurrency
        self.events: dict[str, Event] = {}
        self.executor = ThreadPoolExecutor(concurrency, thread_name_prefix='ig-engine')
        self.declarations = engines.inventory(sandbox)
        self.closed = False
        self.attachments = db.root / 'attachments'
        self.attachments.mkdir(mode=0o700, exist_ok=True)
        with db.transaction() as conn:
            conn.execute("UPDATE execution SET state='interrupted', ended_at=?, error=? "
                         "WHERE state IN ('pending','running')", (now(), TOOL_ERRORS['interrupted']))

    def shutdown(self):
        with self.db.lock:
            self.closed = True
            for cancel in self.events.values():
                cancel.set()
        self.executor.shutdown(wait=True)

    def upload(self, case_id: str, file: UploadFile) -> dict:
        new = new_id()
        path = self.attachments / new
        name = (file.filename or 'original').replace('\\', '/').rsplit('/', 1)[-1]
        if len(name) > 160 or not name.isprintable() or name in ('', '.', '..'):
            raise HTTPException(422, 'El nombre del archivo no es válido.')
        with self.db.lock:
            try:
                with self.db.transaction() as conn:
                    require_case(conn, case_id)
                    prefix = file.file.read(12)
                    file.file.seek(0)
                    media = _type(prefix)
                    if media is None:
                        raise HTTPException(422, 'Formato no admitido. Usa JPEG, PNG, GIF, TIFF, WebP o PDF.')
                    try:
                        size, checksum, _ = store_original(self.db.root, new, name, file.file, FILE_LIMIT)
                    except ValueError as error:
                        raise HTTPException(422, str(error)) from error
                    existing = conn.execute('SELECT * FROM execution_input WHERE case_id=? AND sha256=?',
                                            (case_id, checksum)).fetchone()
                    if existing:
                        remove_attachment_files(self.db.root, [new])
                        return dict(existing)
                    conn.execute('INSERT INTO execution_input VALUES (?,?,?,?,?,?,?)',
                                 (new, case_id, name, media, size, checksum, now()))
                    return dict(conn.execute('SELECT * FROM execution_input WHERE id=?', (new,)).fetchone())
            except BaseException:
                path.unlink(missing_ok=True)
                raise

    def search_blocked(self) -> bool:
        return monotonic() < self.search_blocked_until

    def submit(self, case_id: str, payload: Batch):
        if payload.kind == 'phone' and not payload.context and not payload.value.strip().startswith('+') and self.preferences:
            # A number without international prefix uses the default region from Configuración.
            payload = payload.model_copy(update={'context': self.preferences.get().phone_region})
        value = valid_input(payload.kind, payload.scope, payload.value, payload.context)
        selected = sorted(set(payload.tool_ids))
        tools = self.tool_ids(payload.scope, selected)
        payload_bytes = json.dumps([payload.scope, payload.kind, value, payload.context, selected], ensure_ascii=False)
        request_hash = hashlib.sha256(payload_bytes.encode()).hexdigest()
        created = []
        with self.db.lock:
            if self.closed:
                raise HTTPException(503, 'El ejecutor se está deteniendo.')
            with self.db.transaction() as conn:
                require_case(conn, case_id)
                existing = conn.execute('SELECT * FROM execution WHERE case_id=? AND request_id=? ORDER BY adapter_id',
                                        (case_id, payload.request_id)).fetchall()
                if existing:
                    if existing[0]['request_hash'] != request_hash:
                        raise HTTPException(409, 'El identificador de solicitud ya corresponde a otra consulta.')
                    return [_view(row) for row in existing]
                limit = conn.execute("SELECT count(*) FROM execution WHERE state IN ('pending','running')").fetchone()[0]
                if limit + len(selected) > MAX_QUEUED:
                    raise HTTPException(409, 'Hay demasiadas ejecuciones pendientes.')
                input_file = value if payload.kind in ('image', 'file') else None
                if input_file:
                    original = conn.execute('SELECT * FROM execution_input WHERE id=? AND case_id=?',
                                            (input_file, case_id)).fetchone()
                    if not original or payload.kind == 'image' and not original['media_type'].startswith('image/'):
                        raise HTTPException(422, 'Selecciona un archivo autorizado de este expediente y del formato indicado.')
                if 'ghunt' in selected and not (self.credentials and self.credentials.ghunt_ready()):
                    raise HTTPException(409, 'Configura las credenciales de GHunt en Configuración → Herramientas locales.')
                if 'websearch' in selected and self.search_blocked():
                    raise HTTPException(409, TOOL_ERRORS['blocked'])
                available = {row['id']: row for row in self.declarations if row['available']}
                for adapter in selected:
                    engine = available.get(adapter)
                    if engine is None or payload.kind not in engine['input_types']:
                        raise HTTPException(422, 'Motor no disponible para esta consulta.')
                    tool = tools.get(adapter)
                    if tool is None:
                        raise HTTPException(409, 'El motor necesita una entrada activa del catálogo en este ámbito.')
                    job = new_id()
                    conn.execute('''INSERT INTO execution (id,case_id,scope,tool_id,tool_name,tool_version,adapter_id,
                        kind,input,input_file,params,state,created_at,request_id,request_hash)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,'pending',?,?,?)''',
                        (job, case_id, payload.scope, tool, engine['name'], engine['version'], adapter,
                         payload.kind, value, input_file, json.dumps({'context': payload.context}, ensure_ascii=False),
                         now(), payload.request_id, request_hash))
                    created.append(job)
                saved = [_view(conn.execute('SELECT * FROM execution WHERE id=?', (job,)).fetchone())
                         for job in created]
            for job in created:
                cancel = Event()
                self.events[job] = cancel
                self.executor.submit(self._run, job, cancel)
            return saved

    def cancel(self, case_id: str, job: str):
        with self.db.transaction() as conn:
            row = conn.execute('SELECT state FROM execution WHERE id=? AND case_id=?', (job, case_id)).fetchone()
            if row is None:
                raise HTTPException(404, 'Ejecución no encontrada.')
            if row['state'] not in ACTIVE or job not in self.events:
                raise HTTPException(409, 'La ejecución ya terminó.')
            self.events[job].set()
            if row['state'] == 'pending':
                conn.execute("UPDATE execution SET state='cancelled', ended_at=?, error=? WHERE id=?",
                             (now(), TOOL_ERRORS['cancelled'], job))

    def _run(self, job: str, cancel: Event) -> None:
        try:
            with self.db.transaction() as conn:
                row = conn.execute('SELECT * FROM execution WHERE id=?', (job,)).fetchone()
                if row is None or row['state'] != 'pending':
                    return
                if cancel.is_set():
                    self._finish(conn, job, 'interrupted' if self.closed else 'cancelled')
                    return
                conn.execute("UPDATE execution SET state='running', started_at=? WHERE id=?", (now(), job))
                file = (conn.execute('SELECT * FROM execution_input WHERE id=?', (row['input_file'],)).fetchone()
                        if row['input_file'] else None)
            try:
                private = verified_attachment(self.db.root, file) if file is not None else None
            except ValueError:
                with self.db.transaction() as conn:
                    self._finish(conn, job, 'failed', 'file')
                return
            result = engines.run(row['adapter_id'], self.sandbox, row['input'], json.loads(row['params'])['context'],
                                 cancel, file=private, credentials=self.credentials,
                                 preferences=self.preferences.get() if self.preferences else None)
            if row['adapter_id'] == 'websearch' and engines.web_results(result)[2]:
                self.search_blocked_until = monotonic() + SEARCH_COOLDOWN
                with self.db.transaction() as conn:
                    self._finish(conn, job, 'failed', 'blocked')
                return
            facts, negative = self._facts(row, file, result)
            with self.db.transaction() as conn:
                cause = (('interrupted' if self.closed else 'cancelled') if cancel.is_set() else
                         result.state if result.state != 'exited' else 'exit_status' if result.code and not negative else None)
                if facts:
                    for number, fact in enumerate(facts):
                        if row['input_file'] is None:
                            # The starting datum shown in the evidence detail ("Dato de partida").
                            fact['data'] = {**fact['data'], 'query': {'kind': row['kind'], 'value': row['input']}}
                        self.ingest(conn, case_id=row['case_id'], scope=row['scope'], tool_id=row['tool_id'],
                                    tool_name=row['tool_name'], tool_version=row['tool_version'], execution_id=job,
                                    event_id=f'{job}:{number}', **fact)
                    self._finish(conn, job, 'partial' if cause else 'completed', cause)
                elif cause:
                    self._finish(conn, job, cause if cause in ('cancelled', 'timeout', 'interrupted') else 'failed', cause)
                elif negative:
                    self._finish(conn, job, 'no_results')
                else:
                    self._finish(conn, job, 'failed', 'invalid_output')
        except engines.CredentialsMissing:
            with self.db.transaction() as conn:
                self._finish(conn, job, 'failed', 'credentials')
        except (OSError, ValueError, HTTPException, sqlite3.Error):
            with self.db.transaction() as conn:
                self._finish(conn, job, 'failed', 'persistence')
        finally:
            with self.db.lock:
                self.events.pop(job, None)

    @staticmethod
    def _facts(row, file, result) -> tuple[list[dict], bool]:
        engine = row['adapter_id']
        if engine in ('sherlock', 'maigret'):
            found, negative = engines.profiles(result)
            return [{'kind': 'profile', 'title': f'Perfil público en {item["site"]}',
                     'description': f'{row["tool_name"]} encontró una referencia pública para el alias consultado. '
                                    'No acredita la identidad del titular.',
                     'url': item['url'], 'source': item['site'],
                     'data': {'fact_type': 'profile_reference', 'resource_id': item['url']}, 'original': item}
                    for item in found], negative
        if engine == 'whatsmyname':
            found, negative = engines.wmn_profiles(result)
            return [{'kind': 'profile', 'title': f'Perfil público en {item["site"]}',
                     'description': 'WhatsMyName encontró una referencia pública para el alias consultado. '
                                    'No acredita la identidad del titular.',
                     'url': item['url'], 'source': item['site'],
                     'data': {'fact_type': 'profile_reference', 'resource_id': item['url']}, 'original': item}
                    for item in found], negative
        if engine == 'leaks':
            found, negative = engines.leak_sources(result)
            return [{'kind': 'exposure', 'title': f'Exposición en filtración: {item["name"]}',
                     'description': f'{" y ".join(item["via"])} indica que el correo consultado aparece en esta filtración'
                                    + (f' ({item["date"]})' if item['date'] else '') + '. No se recuperan contraseñas '
                                    'ni datos expuestos.', 'url': None, 'source': item['name'],
                     'data': {'fact_type': 'breach_exposure', 'resource_id': f'{row["input"]}|{item["name"]}'},
                     'original': item} for item in found], negative
        if engine == 'websearch':
            found, negative, _ = engines.web_results(result)
            return [{'kind': 'mention', 'title': item['title'] or f'Mención en {urlsplit(item["url"]).hostname}',
                     'description': (item['snippet'] or 'Página que menciona el dato consultado.')
                                    + ' Coincidencia textual: no acredita relación con la persona.',
                     'url': item['url'], 'source': urlsplit(item['url']).hostname or 'Búsqueda web',
                     'data': {'fact_type': 'web_mention', 'resource_id': item['url']}, 'original': item}
                    for item in found], negative
        if engine in ('holehe', 'ignorant'):
            found, negative = engines.accounts(result)
            label = 'correo' if engine == 'holehe' else 'teléfono'
            return [{'kind': 'account', 'title': f'Cuenta registrada en {site}',
                     'description': f'{row["tool_name"]} indica que {site} tiene una cuenta asociada al {label} consultado. '
                                    'No identifica al titular.', 'url': None, 'source': site,
                     'data': {'fact_type': 'registered_account', 'resource_id': f'{site}|{row["input"]}'},
                     'original': {'site': site}} for site in found], negative
        if engine == 'ghunt':
            found, negative = engines.google_account(result)
            return [{'kind': 'account', 'title': 'Cuenta de Google asociada al correo',
                     'description': f'Identificador Gaia {item["gaia"]}' + (f' · nombre público: {item["name"]}' if item['name'] else ''),
                     'url': f'https://www.google.com/maps/contrib/{item["gaia"]}', 'source': 'Google',
                     'data': {'fact_type': 'google_account', 'resource_id': item['gaia']}, 'original': item}
                    for item in found], negative
        if engine == 'h8mail':
            found, negative = engines.breaches(result)
            return [{'kind': 'exposure', 'title': f'Exposición en filtración: {name}',
                     'description': 'h8mail indica que el correo consultado aparece en esta fuente. '
                                    'No se recuperan ni guardan contraseñas, hashes ni datos asociados.',
                     'url': None, 'source': name,
                     'data': {'fact_type': 'breach_exposure', 'resource_id': f'{row["input"]}|{name}'},
                     'original': {'source': name}} for name in found], negative
        if engine == 'spiderfoot':
            found, negative = engines.dns(result, row['input'])
            return [{'kind': 'dns', 'title': f'Resolución DNS de {row["input"]}',
                     'description': f'{item["type"]}: {item["value"]} (módulo sfp_dnsresolve)', 'url': None,
                     'source': 'DNS público',
                     'data': {'fact_type': 'dns_resolution', 'resource_id': f'{row["input"]}|{item["value"]}',
                              'fact_value': item['value']}, 'original': item} for item in found], negative
        fields, negative = engines.fields(engine, result)
        if not fields:
            return [], negative
        is_file = file is not None
        resource = file['sha256'] if is_file else fields['e164']
        data = {'fact_type': 'file_metadata' if is_file else 'phone_numbering', 'resource_id': resource,
                'metadata': fields}
        if not is_file and fields.get('country'):
            data['fact_value'] = str(fields['country'])
        text = ' · '.join(f'{LABELS.get(key, key)}: {", ".join(map(str, value)) if isinstance(value, list) else value}'
                         for key, value in fields.items())
        return [{'kind': row['kind'], 'title': f'Metadatos de {file["name"]}' if is_file else 'Metadatos de numeración',
                 'description': text, 'url': None, 'data': data, 'original': fields,
                 'source': f'Archivo local · SHA-256 {resource}' if is_file else 'Metadatos de numeración sin conexión'}], negative

    @staticmethod
    def _finish(conn, job, state, cause=None):
        conn.execute('UPDATE execution SET state=?, ended_at=?, error=? WHERE id=?',
                     (state, now(), TOOL_ERRORS.get(cause or state), job))

    def router(self) -> APIRouter:
        api = APIRouter(prefix='/api')

        @api.get('/starting-types/{scope}')
        def types(scope: Scope):
            return [{'id': key, 'name': label} for key, (label, scopes) in TYPES.items() if scope in scopes]

        @api.get('/engines')
        def inventory():
            rows = [{**row, 'available': False, 'reason': TOOL_ERRORS['blocked']}
                    if row['id'] == 'websearch' and row['available'] and self.search_blocked() else row
                    for row in self.declarations]
            return {'engines': rows, 'isolation_error': self.sandbox.error, 'parallelism': self.concurrency}

        @api.post('/engines/recheck')
        def recheck():
            self.declarations = engines.inventory(self.sandbox, refresh=True)
            return inventory()

        @api.post('/cases/{case_id}/execution-input', status_code=201)
        def upload(case_id: str, file: Annotated[UploadFile, File()]):
            return self.upload(case_id, file)

        @api.get('/cases/{case_id}/execution-input/{file_id}')
        def input_info(case_id: str, file_id: str):
            with self.db.transaction() as conn:
                row = conn.execute('SELECT * FROM execution_input WHERE case_id=? AND id=?', (case_id, file_id)).fetchone()
                if row is None:
                    raise HTTPException(404, 'Original no encontrado.')
                return dict(row)

        @api.get('/cases/{case_id}/execution-input/{file_id}/download')
        def download_original(case_id: str, file_id: str):
            with self.db.transaction() as conn:
                row = conn.execute('SELECT * FROM execution_input WHERE case_id=? AND id=?', (case_id, file_id)).fetchone()
                if row is None:
                    raise HTTPException(404, 'Original no encontrado.')
                try:
                    stream = open_verified_attachment(self.db.root, row)
                except ValueError as error:
                    raise HTTPException(409, str(error)) from error
            return StreamingResponse(iter(lambda: stream.read(1024 * 1024), b''), media_type='application/octet-stream',
                                     headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(row['name']),
                                              'Content-Length': str(row['size'])}, background=BackgroundTask(stream.close))

        @api.get('/cases/{case_id}/executions')
        def history(case_id: str, scope: Scope | None = None):
            with self.db.transaction() as conn:
                require_case(conn, case_id)
                rows = conn.execute('SELECT * FROM execution WHERE case_id=? AND (? IS NULL OR scope=?) '
                                    'ORDER BY created_at DESC, id LIMIT 200', (case_id, scope, scope))
                return [_view(row) for row in rows]

        @api.post('/cases/{case_id}/executions', status_code=202)
        def submit(case_id: str, payload: Batch):
            return self.submit(case_id, payload)

        @api.post('/cases/{case_id}/executions/{job}/cancel', status_code=204)
        def cancel(case_id: str, job: str):
            self.cancel(case_id, job)
            return Response(status_code=204)

        return api
