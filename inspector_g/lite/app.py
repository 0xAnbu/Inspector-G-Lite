from collections.abc import Callable
from contextlib import asynccontextmanager
import os
from pathlib import Path
import shutil

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import cases, evidence, execution, graph, investigation, knowledge, portability, reports, statistics
from .db import Database, REPO_ROOT, Scope
from .credentials import Credentials
from .preferences import Preferences
from .sandbox import Sandbox

SAFE_METHODS = frozenset(('GET', 'HEAD', 'OPTIONS'))
CSP = ("default-src 'self'; connect-src 'self'; img-src 'self' blob: data:; "
       "base-uri 'none'; frame-src 'self'; frame-ancestors 'none'; object-src 'none'; form-action 'self'; "
       "style-src 'self' 'unsafe-inline'")


def create_app(data_dir: Path, *, frontend: Path | None = None, port: int = 8765,
               knowledge_dir: Path | None = None, container: bool = False, concurrency: int = 2) -> FastAPI:
    if not 1 <= concurrency <= 4:
        raise ValueError('El paralelismo debe estar entre 1 y 4.')
    portability.recover_restore(data_dir.resolve())
    db = Database(data_dir)
    schemas = (knowledge.SCHEMA, execution.SCHEMA, evidence.SCHEMA, graph.SCHEMA, reports.SCHEMA, statistics.SCHEMA)
    db.initialize(*schemas)
    directory = knowledge_dir if knowledge_dir is not None else REPO_ROOT / 'catalog'
    library = knowledge.Knowledge(directory)
    sandbox = Sandbox(db.root)

    def tool_ids(scope: Scope, requested: list[str]) -> dict[str, str]:
        available: dict[str, str] = {}
        for item in sorted(library.catalog().entries, key=lambda entry: entry.id):
            if (item.scope == scope and item.integration == 'internal' and item.adapter_id in requested
                    and not item.hidden and item.status != 'broken'):
                available.setdefault(item.adapter_id, item.id)
        return available

    secrets = Credentials(db.root)
    preferences = Preferences(db.root)
    runner = execution.Runner(db, sandbox, evidence.ingest, tool_ids, concurrency, credentials=secrets,
                              preferences=preferences)

    def ghunt_login(home: Path, method: str, secret: str) -> None:
        from .engines import PYTHON_SPACE, _binary
        binary, binds = _binary('ghunt')
        (home / '.malfrats').mkdir(mode=0o700)
        sandbox.run([str(binary), 'login'], binds=binds, writable={home / '.malfrats': '/tmp/.malfrats'},
                    stdin=f'{method}\n{secret}\n'.encode(), network=True, timeout=120, address_space=PYTHON_SPACE)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            yield
        finally:
            await run_in_threadpool(runner.shutdown)

    app = FastAPI(title='Inspector-G', docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan,
                  telemetry={'tracing': False, 'metrics': False, 'logs': False, 'auto_configure': False},
                  max_body_size=550 * 1024 * 1024)
    app.state.db = db
    allowed = frozenset((f'localhost:{port}', f'127.0.0.1:{port}'))

    def secure(response):
        response.headers.setdefault('Content-Security-Policy', CSP)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
        return response

    @app.middleware('http')
    async def local_only(request: Request, call_next: Callable):
        hosts = request.headers.getlist('host')
        host = hosts[0].lower() if len(hosts) == 1 else ''
        if host not in allowed:
            return secure(JSONResponse({'detail': 'Host local no permitido.'}, 400))
        origins = request.headers.getlist('origin')
        if (origins and origins != [f'http://{host}']) or (
            request.url.path.startswith('/api/') and request.headers.get('sec-fetch-site') == 'cross-site'
        ):
            return secure(JSONResponse({'detail': 'Origen no permitido.'}, 403))
        if request.method not in SAFE_METHODS and request.headers.getlist('x-inspector-g') != ['1']:
            return secure(JSONResponse({'detail': 'Solicitud local sin autorización de origen.'}, 403))
        response = await call_next(request)
        if request.url.path.startswith('/api/'):
            response.headers['Cache-Control'] = 'no-store'
        return secure(response)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, error: RequestValidationError):
        # Do not echo raw documents or inputs rejected by Pydantic.
        fields = ['.'.join(str(part) for part in item['loc'][1:]) for item in error.errors()]
        return JSONResponse({'detail': 'Revisa los datos indicados.', 'fields': fields}, 422)

    # Every new case starts with one draft report titled like the case, in its initial scope.
    app.include_router(cases.router(db, lambda case_id: portability.delete_case(db, case_id),
                                    lambda conn, case: reports.insert_report(conn, case, case['scope'], case['name'])))
    app.include_router(knowledge.router(db, directory, knowledge=library))
    app.include_router(evidence.router(db))
    app.include_router(graph.router(db))
    app.include_router(reports.router(db))
    app.include_router(statistics.router(db))
    app.include_router(portability.router(db, schemas))
    app.include_router(investigation.router(db, library))
    app.include_router(runner.router())
    app.include_router(secrets.router(ghunt_login))
    app.include_router(preferences.router())

    @app.get('/api/health')
    def health():
        with db.transaction() as conn:
            integrity = conn.execute('PRAGMA quick_check(1)').fetchone()[0]
        try:
            library.catalog()
        except HTTPException as error:
            catalog_error = str(error.detail)
        else:
            catalog_error = None
        return {'sqlite': integrity, 'data_dir': str(db.root), 'free_bytes': shutil.disk_usage(db.root).free,
                'storage_writable': os.access(db.root, os.W_OK), 'catalog_error': catalog_error,
                'platform': 'Docker' if container else 'Linux'}

    if frontend is not None:
        app.mount('/', StaticFiles(directory=frontend, html=True), name='spa')
    return app
