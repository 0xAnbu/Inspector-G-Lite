"""Private case ZIPs and complete offline snapshots of the Lite data directory."""

from contextlib import closing, contextmanager
import hashlib
import hmac
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import struct
import tempfile
from typing import Literal
import zipfile
import zlib

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pydantic import ValidationError
from starlette.background import BackgroundTask

from . import portability_records as records
from .db import Database, SCHEMA, require_case
from .execution import active_runs

_DB = 'research.sqlite3'
_ATTACHMENTS = 'attachments'
_CASE = 'case.json'
_MANIFEST = 'manifest.json'
_PENDING = '.restore-pending'
_CLEANUP = '.restore-cleanup'
_BACKUP_DB = 'previous.sqlite3'
_BACKUP_FILES = 'previous-attachments'
_CHUNK = 1024 * 1024
_ARCHIVE_LIMIT = 512 * _CHUNK
_BODY_LIMIT = _ARCHIVE_LIMIT + 2 * _CHUNK
_CASE_LIMIT = 16 * _CHUNK
_MANIFEST_LIMIT = _CHUNK
_ENTRY_LIMIT = 4096
_VERSION = 1
_MEDIA = {'application/zip', 'application/octet-stream'}
_QUIET = 'Hay ejecuciones activas. Termina o cancela las ejecuciones antes de continuar.'
Strategy = Literal['reject', 'copy', 'replace']


def _limit(name):
    if name == _DB:
        return _ARCHIVE_LIMIT
    if name == _CASE:
        return _CASE_LIMIT
    if name == _MANIFEST:
        return _MANIFEST_LIMIT
    return records.MAX_FILE


def _member_name(name, data_name):
    if name in {_MANIFEST, data_name}:
        return True
    prefix, slash, identifier = name.partition('/')
    return prefix == _ATTACHMENTS and bool(slash and records.HEX_ID.fullmatch(identifier))


def _transfer(source, target, size):
    """Copy and hash exactly the declared bytes, retaining only enough for type detection."""
    hashed = hashlib.sha256()
    prefix = b''
    remaining = size
    while remaining:
        block = source.read(min(remaining, _CHUNK))
        records.need(block, 'Un miembro del paquete está incompleto.')
        if not prefix:
            prefix = block[:16]
        if target is not None:
            target.write(block)
        hashed.update(block)
        remaining -= len(block)
    records.need(not source.read(1), 'Un tamaño no coincide con lo declarado.')
    return hashed.hexdigest(), prefix


def _media_matches(prefix, media):
    if media == 'application/octet-stream':
        return True  # Never rendered inline.
    if media == 'image/webp':
        return prefix[:4] == b'RIFF' and prefix[8:12] == b'WEBP'
    magic = {
        'image/png': (b'\x89PNG\r\n\x1a\n',), 'image/jpeg': (b'\xff\xd8\xff',),
        'image/gif': (b'GIF87a', b'GIF89a'), 'image/tiff': (b'II*\0', b'MM\0*'),
        'application/pdf': (b'%PDF-',),
    }
    return media in magic and prefix.startswith(magic[media])


def _zip_bounds(path):
    # Inspect the bounded end record before zipfile allocates the central directory.
    # The supported package limits need neither multi-disk archives nor ZIP64.
    with path.open('rb') as stream:
        size = os.fstat(stream.fileno()).st_size
        amount = min(size, 65_557)
        stream.seek(-amount, os.SEEK_END)
        tail = stream.read(amount)
    i = tail.rfind(b'PK\x05\x06')
    records.need(0 <= i <= amount - 22, 'El archivo no es un ZIP completo.')
    _, disk, directory_disk, counted, entries, length, offset, comment = struct.unpack_from('<4s4H2LH', tail, i)
    records.need(disk == directory_disk == 0 and counted == entries <= _ENTRY_LIMIT
                 and length <= 2 * _CHUNK and offset + length == size - amount + i and i + 22 + comment == amount,
                 'El índice del ZIP no es válido o supera los límites.')
    return entries


def _sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _private_directory(path, *, create=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise OSError('El directorio de datos no es privado.')


def _read_bundle(path, staged, kind):
    data_name = _CASE if kind == 'case' else _DB
    count = _zip_bounds(path)
    with zipfile.ZipFile(path) as archive:
        members = {}
        size = 0
        infos = archive.infolist()
        records.need(len(infos) == count)
        for item in infos:
            name = item.orig_filename
            mode = (item.external_attr >> 16) & 0o170000
            records.need(name == item.filename and _member_name(name, data_name) and name not in members
                         and mode in (0, stat.S_IFREG) and not item.external_attr & 0x10
                         and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                         and not item.flag_bits & (1 | 32 | 64 | 8192), 'El ZIP contiene miembros no permitidos o repetidos.')
            records.need(0 < item.file_size <= _limit(name), 'Un miembro del ZIP supera los límites.')
            size += item.file_size
            records.need(size <= _ARCHIVE_LIMIT, 'La expansión del ZIP supera 512 MiB.')
            members[name] = item
        records.need(members.keys() >= {_MANIFEST, data_name}, 'Falta el manifiesto o los datos del paquete.')
        manifest = records.decode_json(archive.read(members[_MANIFEST]))
        records.need(type(manifest) is dict and manifest.keys() == {'format', 'version', 'kind', 'files'}
                     and manifest['format'] == 'inspector-g-lite' and type(manifest['version']) is int
                     and manifest['version'] == _VERSION and manifest['kind'] == kind,
                     'El manifiesto no corresponde a esta operación o versión.')
        files = manifest['files']
        records.need(type(files) is dict and files.keys() == (members.keys() - {_MANIFEST}),
                     'El contenido no coincide con el manifiesto.')
        staged.mkdir(mode=0o700)
        (staged / _ATTACHMENTS).mkdir(mode=0o700)
        prefixes = {}
        for name, metadata in files.items():
            item = members[name]
            records.need(type(metadata) is dict and metadata.keys() == {'size', 'sha256'}
                         and type(metadata['size']) is int and metadata['size'] == item.file_size
                         and isinstance(metadata['sha256'], str) and records.HASH.fullmatch(metadata['sha256']),
                         'Un tamaño o una huella del manifiesto no es válido.')
            fd = os.open(staged / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, 'wb') as target, archive.open(item) as source:
                digest, prefix = _transfer(source, target, item.file_size)
                records.need(digest == metadata['sha256'], 'La huella SHA-256 de un miembro no coincide.')
                target.flush()
                os.fsync(target.fileno())
                prefixes[name] = prefix
        _sync_dir(staged / _ATTACHMENTS)
        _sync_dir(staged)
        return files, prefixes


def _check_originals(expected, manifest, prefixes, data_name):
    names = {data_name}
    for row in expected:
        name = f'{_ATTACHMENTS}/{row["id"]}'
        records.need(name not in names and name in manifest
                     and manifest[name]['size'] == row['size'] and manifest[name]['sha256'] == row['sha256']
                     and _media_matches(prefixes[name], row['media_type']),
                     'El tamaño, tipo o SHA-256 de un original no coincide con su registro.')
        names.add(name)
    records.need(names == manifest.keys(), 'El paquete contiene originales no referenciados.')


def _open_original(directory_fd, row):
    records.need(records.HEX_ID.fullmatch(row['id']))
    fd = os.open(row['id'], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
    original = os.fdopen(fd, 'rb')
    try:
        info = os.fstat(fd)
        records.need(stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
                     and not info.st_mode & 0o077 and info.st_size == row['size'], 'Un original local no es válido.')
        return original
    except BaseException:
        original.close()
        raise


def _write_bundle(path, *, kind, data, data_size, root, originals):
    data_name = _CASE if kind == 'case' else _DB
    records.need(0 < data_size <= _limit(data_name), 'Los datos superan el límite del paquete portable.')
    manifest = {}
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_STORED, allowZip64=False) as archive:
        if kind == 'case':
            archive.writestr(data_name, data)
            manifest[data_name] = {'size': data_size, 'sha256': hashlib.sha256(data).hexdigest()}
        else:
            with data.open('rb') as source, archive.open(data_name, 'w') as target:
                digest, _ = _transfer(source, target, data_size)
            manifest[data_name] = {'size': data_size, 'sha256': digest}
        if originals:
            directory = root / _ATTACHMENTS
            _private_directory(directory)
            fd = os.open(directory, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
            try:
                total = data_size
                for row in originals:
                    name = f'{_ATTACHMENTS}/{row["id"]}'
                    total += row['size']
                    if total + _MANIFEST_LIMIT > _ARCHIVE_LIMIT or len(manifest) >= _ENTRY_LIMIT - 1:
                        raise HTTPException(413, 'Los datos superan el límite del paquete portable (512 MiB o 4096 miembros).')
                    records.need(name not in manifest and 0 < row['size'] <= _limit(name))
                    with _open_original(fd, row) as source, archive.open(name, 'w') as target:
                        digest, prefix = _transfer(source, target, row['size'])
                    records.need(digest == row['sha256'] and _media_matches(prefix, row['media_type']),
                                 'El tipo o la huella SHA-256 de un original local no coincide.')
                    manifest[name] = {'size': row['size'], 'sha256': digest}
            finally:
                os.close(fd)
        encoded = records.encode_json({'format': 'inspector-g-lite', 'version': _VERSION, 'kind': kind, 'files': manifest})
        records.need(len(encoded) <= _MANIFEST_LIMIT and sum(row['size'] for row in manifest.values()) + len(encoded) <= _ARCHIVE_LIMIT,
                     'Los datos superan el límite del paquete portable.')
        archive.writestr(_MANIFEST, encoded)


@contextmanager
def _open_snapshot(path):
    with path.open('rb') as stream:
        header = stream.read(100)
    records.need(header[:16] == b'SQLite format 3\0' and header[18:20] == b'\x01\x01', 'La copia SQLite no es autónoma.')
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA trusted_schema = OFF')
        page_size = conn.execute('PRAGMA page_size').fetchone()[0]
        pages = conn.execute('PRAGMA page_count').fetchone()[0]
        records.need(page_size * pages == path.stat().st_size, 'El tamaño de la copia SQLite no es válido.')
        yield conn


def _require_idle(conn, case_id=None):
    if active_runs(conn, case_id):
        raise HTTPException(409, _QUIET)


def _move(src, dst):
    os.replace(src, dst)
    _sync_dir(src.parent)
    if dst.parent != src.parent:
        _sync_dir(dst.parent)


def recover_restore(root: Path):
    """Undo an uncommitted full restore before opening the stable SQLite path."""
    root = root.resolve()
    pending, cleanup = root / _PENDING, root / _CLEANUP
    if cleanup.exists() or cleanup.is_symlink():
        _private_directory(cleanup)
        shutil.rmtree(cleanup)
    if not pending.exists() and not pending.is_symlink():
        return
    _private_directory(root)
    _private_directory(pending)
    previous_files = pending / _BACKUP_FILES
    if previous_files.exists():
        originals = root / _ATTACHMENTS
        if originals.exists():
            _move(originals, pending / 'discarded-attachments')
        _move(previous_files, originals)
    previous_db = pending / _BACKUP_DB
    if previous_db.exists():
        _move(previous_db, root / _DB)
    _move(pending, cleanup)
    shutil.rmtree(cleanup)


def _publish_restore(db, staged, schema):
    candidate, cleanup = db.root / _PENDING, db.root / _CLEANUP
    originals = db.root / _ATTACHMENTS
    try:
        _private_directory(originals, create=True)
        if candidate.exists() or cleanup.exists():
            recover_restore(db.root)
        # Journal activation precedes mutation; the journal only holds fixed names.
        _move(staged, candidate)
        _move(db.path, candidate / _BACKUP_DB)
        _move(originals, candidate / _BACKUP_FILES)
        _move(candidate / _ATTACHMENTS, originals)
        _move(candidate / _DB, db.path)
        with _open_snapshot(db.path) as conn:
            records.need(records.expected_schema(conn) == schema
                         and conn.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok',
                         'La base de datos publicada no es válida.')
        # The durable rename is the commit point. Cleanup is safe after it.
        _move(candidate, cleanup)
    except (OSError, sqlite3.Error, records.InvalidArchive) as exc:
        try:
            recover_restore(db.root)
        except OSError as rollback_error:
            raise HTTPException(500, 'No se pudo completar la recuperación. Reinicia Inspector-G para recuperar los datos anteriores.') from rollback_error
        raise HTTPException(500, 'No se pudo publicar la copia. Se conservaron los datos anteriores.') from exc
    shutil.rmtree(cleanup, ignore_errors=True)


def _case_originals(conn, case_id):
    result = set()
    for table in records.FILES:
        result.update(row['id'] for row in conn.execute(
            f'SELECT id FROM {table} WHERE {records.CASE_TABLES[table]}', (case_id,),
        ))
    return result


def _drop_case(conn, case_id):
    conn.execute('DELETE FROM cases WHERE id=?', (case_id,))
    conn.execute("DELETE FROM operation_settings WHERE key='active_case' AND value=?", (case_id,))


@contextmanager
def _case_mutation(db, workspace):
    retired = workspace / 'retired'
    retired.mkdir(mode=0o700)
    originals = db.root / _ATTACHMENTS
    removed, published = [], []

    def stage(old_ids, new_files):
        _private_directory(originals, create=True)
        if any(not records.HEX_ID.fullmatch(identifier) for identifier in old_ids | set(new_files)):
            raise records.InvalidArchive('Identificador de archivo inválido.')
        for identifier in new_files:
            if identifier not in old_ids and os.path.lexists(originals / identifier):
                raise HTTPException(409, 'El archivo original entra en conflicto con otro registro local.')
        for identifier in old_ids:
            path = originals / identifier
            if os.path.lexists(path):
                if not stat.S_ISREG(path.lstat().st_mode):
                    raise records.InvalidArchive('El original local no es un archivo normal.')
                os.replace(path, retired / identifier)
                removed.append(identifier)
        for identifier, source in new_files.items():
            os.replace(source, originals / identifier)
            published.append(identifier)
        _sync_dir(originals)

    with db.lock:
        try:
            with db.transaction() as conn:
                yield conn, stage
        except BaseException:
            for identifier in published:
                (originals / identifier).unlink(missing_ok=True)
            for identifier in removed:
                os.replace(retired / identifier, originals / identifier)
            if removed or published:
                _sync_dir(originals)
            raise


def delete_case(db: Database, case_id: str):
    """Delete the case and all its originals under the same write lock."""
    try:
        with tempfile.TemporaryDirectory(prefix='.case-', dir=db.root) as temporary:
            with _case_mutation(db, Path(temporary)) as (conn, stage):
                require_case(conn, case_id)
                _require_idle(conn, case_id)
                stage(_case_originals(conn, case_id), {})
                _drop_case(conn, case_id)
    except (OSError, records.InvalidArchive, sqlite3.Error) as exc:
        raise HTTPException(409, 'No se pudo eliminar el expediente y sus archivos de forma segura.') from exc


@contextmanager
def _upload_errors():
    try:
        yield
    except records.InvalidArchive as exc:
        raise HTTPException(422, str(exc)) from exc
    except (sqlite3.Error, zipfile.BadZipFile, zlib.error, ValueError, RecursionError, RuntimeError,
            NotImplementedError, KeyError, TypeError, OverflowError, EOFError, struct.error, ValidationError) as exc:
        raise HTTPException(422, 'El archivo no es un paquete íntegro y compatible de Inspector-G.') from exc
    except OSError as exc:
        raise HTTPException(500, 'No se pudo leer o preparar el paquete en el almacenamiento local.') from exc


async def _upload(request, path):
    if request.headers.get('content-type', '').partition(';')[0].lower() not in _MEDIA:
        raise HTTPException(415, 'Selecciona un archivo ZIP de Inspector-G.')
    hashed = hashlib.sha256()
    size = 0
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'wb') as target:
        async for block in request.stream():
            size += len(block)
            if size > _BODY_LIMIT:
                raise HTTPException(413, 'El archivo supera el límite de 514 MiB.')
            if block:
                await run_in_threadpool(target.write, block)
                hashed.update(block)
    return hashed.digest()


def _collides(conn, case_id):
    row = conn.execute('SELECT id,name,scope,updated_at FROM cases WHERE id=?', (case_id,)).fetchone()
    return dict(row) if row is not None else None


def _impact(conn):
    current_cases = [tuple(row) for row in conn.execute('SELECT id,name,updated_at FROM cases ORDER BY id')]
    current_files = sum(conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for table in records.FILES)
    return current_cases, current_files


def _attachment_download(temporary, path, filename):
    return FileResponse(path, filename=filename, media_type='application/zip',
                        background=BackgroundTask(temporary.cleanup))


def router(db: Database, schemas: tuple[str, ...]) -> APIRouter:
    api = APIRouter(prefix='/api')
    schema_script = SCHEMA + '\n'.join(schemas)
    with closing(sqlite3.connect(':memory:')) as template:
        template.row_factory = sqlite3.Row
        template.executescript(schema_script)
        schema, columns = records.expected_schema(template), records.columns(template)
    signing_key = os.urandom(32)

    def token(kind, digest, impact):
        return hmac.digest(signing_key, kind.encode() + digest + records.encode_json(impact), 'sha256').hex()

    def confirm_token(expected, supplied):
        if not records.HASH.fullmatch(supplied) or not hmac.compare_digest(expected, supplied):
            raise HTTPException(409, 'El archivo o el impacto cambió. Genera una nueva vista previa.')

    @api.get('/cases/{case_id}/export')
    def export_case(case_id: str):
        temporary = tempfile.TemporaryDirectory(prefix='.export-', dir=db.root)
        archive = Path(temporary.name) / 'expediente.zip'
        try:
            with db.transaction() as conn:
                require_case(conn, case_id)
                _require_idle(conn, case_id)
                data = records.get_records(conn, case_id)
                records.check_rows(data, columns)
                records.check_case(data, conn)
                encoded = records.encode_json(data)
                _write_bundle(archive, kind='case', data=encoded, data_size=len(encoded), root=db.root,
                              originals=list(records.file_records(data)))
            return _attachment_download(temporary, archive, f'inspector-g-expediente-{case_id}.zip')
        except BaseException as exc:
            temporary.cleanup()
            if isinstance(exc, (OSError, ValueError, sqlite3.Error, ValidationError)):
                raise HTTPException(409, 'No se pudo exportar el expediente: comprueba los datos y la integridad de sus originales.') from exc
            raise

    @api.get('/portability/backup')
    def download_backup():
        temporary = tempfile.TemporaryDirectory(prefix='.backup-', dir=db.root)
        workspace = Path(temporary.name)
        archive, snapshot = workspace / 'copia.zip', workspace / _DB
        try:
            with db.transaction() as conn:
                _require_idle(conn)
                fd = os.open(snapshot, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.close(fd)
                with closing(sqlite3.connect(snapshot)) as target:
                    conn.backup(target)
                    target.execute('PRAGMA trusted_schema = OFF')
                    target.execute('PRAGMA journal_mode = DELETE')
                    # Settings are an explicit allowlist. Vacuum also excludes deleted settings from free pages.
                    with target:
                        target.execute("DELETE FROM operation_settings WHERE key<>'active_case'")
                    target.execute('VACUUM')
                with _open_snapshot(snapshot) as saved:
                    records.validate_snapshot(saved, schema, columns)
                    originals = list(records.all_files(saved))
                _write_bundle(archive, kind='backup', data=snapshot, data_size=snapshot.stat().st_size, root=db.root,
                              originals=originals)
            snapshot.unlink()
            return _attachment_download(temporary, archive, 'inspector-g-copia.zip')
        except BaseException as exc:
            temporary.cleanup()
            if isinstance(exc, (OSError, ValueError, sqlite3.Error, ValidationError)):
                raise HTTPException(409, 'No se pudo crear una copia íntegra de SQLite y sus archivos originales.') from exc
            raise

    def review_case(workspace, digest, *, supplied=None, strategy='reject'):
        staged = workspace / 'staged'
        manifest, prefixes = _read_bundle(workspace / 'upload.zip', staged, 'case')
        incoming = records.decode_json((staged / _CASE).read_bytes())
        records.check_rows(incoming, columns)
        with closing(sqlite3.connect(':memory:')) as source:
            source.row_factory = sqlite3.Row
            source.execute('PRAGMA foreign_keys = ON')
            source.execute('PRAGMA trusted_schema = OFF')
            source.executescript(schema_script)
            records.insert_records(source, incoming)
            case = records.check_case(incoming, source)
            case_id = case['id']
            files = list(records.file_records(incoming))
            _check_originals(files, manifest, prefixes, _CASE)
            if supplied is None:
                with db.transaction() as conn:
                    records.check_case(incoming, conn)
                    collision = _collides(conn, case_id)
                    running = collision is not None and active_runs(conn, case_id)
                return {'token': token('case', digest, collision), 'case': case, 'collision': collision,
                        'replace_blocked': running, 'evidence': len(incoming['evidence']), 'files': len(files),
                        'reports': len(incoming['report']), 'progress': len(incoming['methodology_progress'])}
            translated, ids = records.copy_records(incoming, source) if strategy == 'copy' else (incoming, {})
        with _case_mutation(db, workspace) as (conn, stage):
            collision = _collides(conn, case_id)
            confirm_token(token('case', digest, collision), supplied)
            if collision and strategy == 'reject':
                raise HTTPException(409, 'Ya existe este expediente. Elige importar como copia o sustituirlo explícitamente.')
            if not collision and strategy == 'replace':
                raise HTTPException(409, 'El expediente que se iba a sustituir ya no existe.')
            old = set()
            records.check_case(incoming, conn)
            if collision and strategy == 'replace':
                _require_idle(conn, case_id)
                old = _case_originals(conn, case_id)
                _drop_case(conn, case_id)
            applied_id = translated['cases'][0]['id']
            try:
                records.insert_records(conn, translated, fresh_integer_ids=True)
            except sqlite3.IntegrityError as exc:
                raise HTTPException(409, 'El paquete contiene identificadores en conflicto con datos locales.') from exc
            conn.execute("INSERT INTO operation_settings VALUES ('active_case', ?) "
                         'ON CONFLICT(key) DO UPDATE SET value=excluded.value', (applied_id,))
            stage(old, {ids.get(row['id'], row['id']): staged / _ATTACHMENTS / row['id'] for row in files})
        return {'case_id': applied_id}

    def review_backup(workspace, digest, *, supplied=None):
        staged = workspace / 'staged'
        manifest, prefixes = _read_bundle(workspace / 'upload.zip', staged, 'backup')
        with _open_snapshot(staged / _DB) as source:
            records.validate_snapshot(source, schema, columns)
            _check_originals(records.all_files(source), manifest, prefixes, _DB)
            cases = source.execute('SELECT count(*) FROM cases').fetchone()[0]
        with db.lock:
            with db.transaction() as conn:
                _require_idle(conn)
                current = _impact(conn)
            challenge = token('restore', digest, current)
            if supplied is None:
                return {'token': challenge, 'cases': cases, 'files': len(manifest) - 1,
                        'current_cases': len(current[0]), 'current_files': current[1]}
            confirm_token(challenge, supplied)
            _publish_restore(db, staged, schema)
        return {'cases': cases, 'files': len(manifest) - 1}

    async def inspect(request, kind, perform, **kwargs):
        # Do not make an investigator upload a large backup before learning that a run blocks it.
        if kind == 'backup':
            def check_idle():
                with db.transaction() as conn:
                    _require_idle(conn)
            await run_in_threadpool(check_idle)
        with _upload_errors():
            with tempfile.TemporaryDirectory(prefix='.portable-', dir=db.root) as temporary:
                workspace = Path(temporary)
                digest = await _upload(request, workspace / 'upload.zip')
                return await run_in_threadpool(perform, workspace, digest, **kwargs)

    @api.post('/portability/case/preview')
    async def preview_case(request: Request):
        return await inspect(request, 'case', review_case)

    @api.post('/portability/case/apply', status_code=201)
    async def apply_case(request: Request, token: str = '', confirm: bool = False, strategy: Strategy = 'reject'):
        if not confirm:
            raise HTTPException(422, 'Confirma la importación del expediente.')
        return await inspect(request, 'case', review_case, supplied=token, strategy=strategy)

    @api.post('/portability/restore/preview')
    async def preview_restore(request: Request):
        return await inspect(request, 'backup', review_backup)

    @api.post('/portability/restore/apply')
    async def apply_restore(request: Request, token: str = '', confirm: bool = False):
        if not confirm:
            raise HTTPException(422, 'Confirma la sustitución de los datos locales por la copia.')
        return await inspect(request, 'backup', review_backup, supplied=token)

    return api
