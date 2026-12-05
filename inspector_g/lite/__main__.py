import argparse
import fcntl
import json
import os
import shutil
from pathlib import Path
import sys

import uvicorn

from .app import create_app
from .db import REPO_ROOT


def merge_shipped_tools(shipped: Path, catalog: Path) -> None:
    """Add tool entries that a newer image ships (e.g. new engines) to the volume catalog.

    Entries already offered once are remembered, so tools the investigator deleted are never re-added and
    existing entries are never modified.
    """
    from .knowledge_documents import Catalog, render
    offered = catalog.with_name('.shipped-ids.json')
    current = Catalog.model_validate_json(catalog.read_bytes())
    image = Catalog.model_validate_json(shipped.read_bytes())
    present = {entry.id for entry in current.entries}
    try:
        known = set(json.loads(offered.read_text(encoding='utf-8')))
        new = [entry for entry in image.entries if entry.id not in known and entry.id not in present]
    except (OSError, ValueError):
        # First upgrade without a record: only engines whose adapter is missing from the volume are added.
        adapters = {(entry.scope, entry.adapter_id) for entry in current.entries if entry.adapter_id}
        new = [entry for entry in image.entries if entry.adapter_id and entry.id not in present
               and (entry.scope, entry.adapter_id) not in adapters]
        known = present
    if new:
        document = current.model_copy(update={'entries': [*current.entries, *new]})
        staged = catalog.with_suffix('.tmp')
        staged.write_bytes(render(Catalog.model_validate(document.model_dump())))
        os.replace(staged, catalog)
    offered.write_text(json.dumps(sorted(known | {entry.id for entry in image.entries})), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser(description='Inspector-G: aplicación local de investigación')
    parser.add_argument('action', nargs='?', choices=('start', 'diagnose'), default='start')
    parser.add_argument('--port', type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('El puerto debe estar entre 1024 y 65535.')
    os.umask(0o077)
    xdg = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
    data = (Path(os.environ.get('INSPECTOR_G_DATA') or xdg / 'inspector-g') / 'lite').resolve()
    frontend = Path(os.environ.get('INSPECTOR_G_FRONTEND') or REPO_ROOT / 'frontend' / 'dist')
    knowledge = Path(os.environ.get('INSPECTOR_G_KNOWLEDGE') or REPO_ROOT / 'catalog')
    container = os.environ.get('INSPECTOR_G_CONTAINER') == '1' and Path('/.dockerenv').exists()
    if container and not os.environ.get('INSPECTOR_G_KNOWLEDGE'):
        # The editable catalog lives in the data volume; the copy shipped in the image seeds it once.
        seeded = data.parent / 'catalog'
        if not seeded.exists():
            shutil.copytree(knowledge, seeded)
        else:
            merge_shipped_tools(knowledge / 'tools.json', seeded / 'tools.json')
        knowledge = seeded
    if args.action == 'diagnose':
        print(f'Python {sys.version.split()[0]} · datos: {data} · interfaz: {frontend}')
        print('Contenedor Docker' if container else 'Instalación Linux nativa')
        if not (frontend / 'index.html').is_file():
            print('Interfaz compilada no disponible. Ejecuta ./inspector-g install.', file=sys.stderr)
            return 1
        return 0
    try:
        if data.is_relative_to(REPO_ROOT):
            raise ValueError('Los datos privados deben estar fuera del repositorio.')
        data.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(data / '.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            parallelism = int(os.environ.get('INSPECTOR_G_PARALLELISM', '2'))
            app = create_app(data, frontend=frontend, port=args.port, knowledge_dir=knowledge,
                             container=container, concurrency=parallelism)
            uvicorn.run(app, host='0.0.0.0' if container else '127.0.0.1', port=args.port,
                        proxy_headers=False, access_log=False, server_header=False)
        finally:
            os.close(fd)
    except BlockingIOError:
        print('La carpeta de datos ya está en uso por Inspector-G.', file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError) as error:
        print(f'No se pudo iniciar Inspector-G: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
