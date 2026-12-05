"""Install pinned, publicly redistributable engine releases from the local CLI."""

import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import platform
import shutil
import sys
import tarfile
import tempfile
from urllib.request import urlopen

from .db import REPO_ROOT

EXIF_VERSION = '13.64'
PHONEINFOGA_VERSION = '2.11.0'
EXIF_SHA = 'dcb9f6be1f6705ee826a92d1522e3fec1d0b3749cdc061b03c46873d5fe204fc'
PHONE_SHA = {
    'x86_64': '6173dfc4ec009a6fe688068bac5a250646f5a8f56409098f5edcc7e404b12a52',
    'aarch64': 'bc8ed51e3e20fe4b82999aac16a7925f783562346563ba4b26e33c90434cd58b',
}
ENGINES = REPO_ROOT / '.tools' / 'lite'
# WhatsMyName site list (CC BY-SA 4.0), pinned to a commit and its SHA-256.
WMN_COMMIT = 'abcb19d6809f0e963e353819c571133b45b6a106'
WMN_SHA = 'a8b8385bee4b4c79f1fcdd458749ec89ba9d8dab94230353d09020b90b436324'
WMN_DATA = ENGINES / f'whatsmyname-{WMN_COMMIT[:7]}' / 'wmn-data.json'
# Python engines are installed from their official PyPI release into private virtual environments.
PYPI = {'sherlock': ('sherlock-project', '0.16.0'), 'maigret': ('maigret', '0.6.7'), 'holehe': ('holehe', '1.61'),
        'ghunt': ('ghunt', '2.3.4'), 'h8mail': ('h8mail', '2.5.6'), 'ignorant': ('ignorant', '1.2')}
# GHunt 2.3.4 pins Pillow<11, which has no wheels for current Python; its other bounds are kept.
NO_DEPS = {'ghunt': ('alive-progress>=3.1.5,<4', 'autoslot>=2022.12.1,<2023', 'beautifulsoup4>=4.12.3,<5',
                     'beautifultable>=1.1,<2', 'dnspython>=2.7,<3', 'geopy>=2.4.1,<3', 'httpx[http2]>=0.27.2,<0.28',
                     'humanize>=4.10,<5', 'imagehash>=4.3.1,<5', 'inflection>=0.5.1,<0.6', 'jsonpickle>=3.3,<4',
                     'packaging>=24.1,<25', 'pillow>=11', 'protobuf>=5.28.2,<6', 'python-dateutil>=2.9',
                     'rich>=13.9.1,<14', 'rich-argparse>=1.5.2,<2')}


def venv(tool: str) -> Path:
    package, version = PYPI[tool]
    return ENGINES / f'{tool}-{version}'


def install_venv(tool: str, *, repair: bool) -> None:
    import subprocess
    package, version = PYPI[tool]
    root = venv(tool)
    if (root / 'bin' / tool).is_file() and not repair:
        return
    stage = ENGINES / f'.{tool}-stage'
    shutil.rmtree(stage, ignore_errors=True)
    subprocess.run(['/usr/bin/python3', '-m', 'venv', str(root if not root.exists() else stage)], check=True)
    target = root if not (stage / 'bin').exists() else stage
    pip = [str(target / 'bin' / 'pip'), 'install', '--quiet', '--disable-pip-version-check']
    if tool in NO_DEPS:
        subprocess.run([*pip, '--no-deps', f'{package}=={version}'], check=True)
        subprocess.run([*pip, *NO_DEPS[tool]], check=True)
    else:
        subprocess.run([*pip, f'{package}=={version}'], check=True)
    if target is stage:
        shutil.rmtree(root)
        os.replace(stage, root)


def release(tool: str) -> tuple[str, str, str, str]:
    if tool == 'exiftool':
        name = f'Image-ExifTool-{EXIF_VERSION}'
        return (EXIF_VERSION, f'https://downloads.sourceforge.net/project/exiftool/{name}.tar.gz',
                EXIF_SHA, f'{name}/exiftool')
    machine = platform.machine()
    arch = {'x86_64': 'x86_64', 'aarch64': 'arm64'}.get(machine)
    if arch is None:
        raise ValueError('Arquitectura no disponible para PhoneInfoga.')
    name = f'phoneinfoga_Linux_{arch}.tar.gz'
    return (PHONEINFOGA_VERSION,
            f'https://github.com/sundowndev/phoneinfoga/releases/download/v{PHONEINFOGA_VERSION}/{name}',
            PHONE_SHA[machine], 'phoneinfoga')


def executable(tool: str) -> Path:
    version, _, _, entry = release(tool)
    return ENGINES / f'{tool}-{version}' / entry


def install(tool: str, *, repair: bool) -> None:
    version, url, checksum, entry = release(tool)
    root = ENGINES / f'{tool}-{version}'
    if (root / entry).is_file() and not repair:
        return
    with tempfile.TemporaryDirectory(dir=ENGINES) as work:
        stage = Path(work)
        downloaded = stage / 'release.tar.gz'
        size = 0
        digest = hashlib.sha256()
        with urlopen(url, timeout=30) as reply, downloaded.open('xb') as target:
            while block := reply.read(1024 * 1024):
                size += len(block)
                if size > 100 * 1024 * 1024:
                    raise ValueError('El paquete supera el tamaño permitido.')
                digest.update(block)
                target.write(block)
        if digest.hexdigest() != checksum:
            raise ValueError('El archivo descargado no coincide con la huella fijada.')
        unpack = stage / 'release'
        with tarfile.open(downloaded, 'r:gz') as archive:
            archive.extractall(unpack, filter='data')
        if not (unpack / entry).is_file():
            raise ValueError('No se encontró el ejecutable fijado.')
        (unpack / entry).chmod(0o755)
        # Never destroy the previous release before the verified replacement is ready.
        previous = stage / 'previous'
        if root.exists():
            os.replace(root, previous)
        try:
            os.replace(unpack, root)
        except OSError:
            if previous.exists():
                os.replace(previous, root)
            raise


def install_wmn(*, repair: bool) -> None:
    if WMN_DATA.is_file() and not repair:
        return
    url = f'https://raw.githubusercontent.com/WebBreacher/WhatsMyName/{WMN_COMMIT}/wmn-data.json'
    with urlopen(url, timeout=30) as reply:
        content = reply.read(20 * 1024 * 1024)
    if hashlib.sha256(content).hexdigest() != WMN_SHA:
        raise ValueError('El archivo descargado no coincide con la huella fijada.')
    WMN_DATA.parent.mkdir(parents=True, exist_ok=True)
    staged = WMN_DATA.with_suffix('.tmp')
    staged.write_bytes(content)
    os.replace(staged, WMN_DATA)


def main() -> int:
    parser = argparse.ArgumentParser(description='Instala los motores locales fijados de Inspector-G.')
    parser.add_argument('tool', nargs='?', choices=('exiftool', 'phoneinfoga', 'whatsmyname', *PYPI))
    parser.add_argument('--repair', action='store_true')
    args = parser.parse_args()
    ENGINES.mkdir(parents=True, mode=0o700, exist_ok=True)
    failed = False
    with (ENGINES / '.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for tool in (args.tool,) if args.tool else ('exiftool', 'phoneinfoga', 'whatsmyname', *PYPI):
            try:
                if tool == 'whatsmyname':
                    install_wmn(repair=args.repair)
                else:
                    (install_venv if tool in PYPI else install)(tool, repair=args.repair)
                print(f'{tool}: versión fijada instalada.')
            except (OSError, ValueError, tarfile.TarError, __import__('subprocess').CalledProcessError) as error:
                print(f'{tool}: no se pudo instalar ({error}).', file=sys.stderr)
                failed = True
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
