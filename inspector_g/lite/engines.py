from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, distribution
import json
from pathlib import Path
import re
import tempfile
from threading import Event

from .install_tools import EXIF_VERSION, PHONEINFOGA_VERSION, PYPI, WMN_COMMIT, WMN_DATA, executable, venv
from .sandbox import PYTHON, Result, Sandbox

PHONE_VERSION = '9.0.45'
# Go reserves virtual address space for heap indexes; writable data has a separate hard limit.
GO_ADDRESS_SPACE = 2 * 1024 * 1024 * 1024
EXIF_FIELDS = frozenset(('File:FileType', 'File:MIMEType', 'File:ImageWidth', 'File:ImageHeight',
                         'EXIF:Orientation', 'EXIF:ImageWidth', 'EXIF:ImageHeight', 'EXIF:ExifImageWidth',
                         'EXIF:ExifImageHeight', 'EXIF:DateTimeOriginal', 'EXIF:CreateDate',
                         'ExifIFD:DateTimeOriginal', 'ExifIFD:CreateDate', 'PNG:ImageWidth', 'PNG:ImageHeight',
                         'PDF:PDFVersion', 'PDF:PageCount', 'QuickTime:ImageWidth', 'QuickTime:ImageHeight'))
PHONE_WORKER = '''
import json, sys
sys.path.insert(0, '/ig-deps')
import phonenumbers as p
from phonenumbers import timezone
from phonenumbers.phonenumberutil import PhoneNumberType
raw, region = sys.argv[1:3]
try:
    n = p.parse(raw, region or None)
except p.NumberParseException:
    print('{"status":"invalid"}')
else:
    if not p.is_valid_number(n):
        print(json.dumps({"status":"invalid", "possible":p.is_possible_number(n)}))
    else:
        print(json.dumps({"status":"valid", "e164":p.format_number(n,p.PhoneNumberFormat.E164),
              "country":p.region_code_for_number(n), "country_code":n.country_code,
              "line_type":PhoneNumberType.to_string(p.number_type(n)), "time_zones":timezone.time_zones_for_number(n)}))
'''


@dataclass(frozen=True)
class Engine:
    id: str
    name: str
    kinds: tuple[str, ...]
    pin: str
    reason: str | None = None
    network: bool = False


ENGINES = {engine.id: engine for engine in (
    Engine('sherlock', 'Sherlock', ('alias',), PYPI['sherlock'][1], network=True),
    Engine('maigret', 'Maigret', ('alias',), PYPI['maigret'][1], network=True),
    Engine('spiderfoot', 'SpiderFoot', ('domain', 'ip'), '4.0.0', network=True),
    Engine('exiftool', 'ExifTool', ('file', 'image'), EXIF_VERSION),
    Engine('phonenumbers', 'Phonenumbers', ('phone',), PHONE_VERSION),
    Engine('holehe', 'Holehe', ('email',), PYPI['holehe'][1], network=True),
    Engine('ghunt', 'GHunt', ('email',), PYPI['ghunt'][1], network=True),
    Engine('h8mail', 'h8mail', ('email',), PYPI['h8mail'][1], network=True),
    Engine('phoneinfoga', 'PhoneInfoga', ('phone',), PHONEINFOGA_VERSION),
    Engine('ignorant', 'Ignorant', ('phone',), PYPI['ignorant'][1], network=True),
    Engine('whatsmyname', 'WhatsMyName', ('alias',), WMN_COMMIT[:7], network=True),
    Engine('leaks', 'Filtraciones', ('email',), '1.0', network=True),
    Engine('websearch', 'Búsqueda web', ('alias', 'email', 'phone', 'name', 'company_name'), '1.0', network=True),
    Engine('maltego', 'Maltego', ('domain', 'ip'), '4.14.1',
           'Instalación manual del proveedor: descarga Maltego Graph, inicia sesión con tu cuenta y activa tu plan. '
           'Inspector-G no ejecuta transforms comerciales.'),
)}


def _package() -> tuple[str | None, Path | None]:
    try:
        pkg = distribution('phonenumbers')
    except PackageNotFoundError:
        return None, None
    path = Path(pkg.locate_file('phonenumbers')).resolve()
    return pkg.version, path if path.is_dir() else None


SPIDERFOOT_SHARE = Path('/usr/share/spiderfoot')
# Passive SpiderFoot module: DNS resolution only. Other modules (active scans, keyed APIs) are not offered.
SPIDERFOOT_MODULES = ('sfp_dnsresolve',)
SITE = re.compile(r'[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}')
PROFILE_LINE = re.compile(r'^\[\+\] ([^:\n]{1,80}): (https?://\S{1,300})$', re.M)
PYTHON_SPACE = 4 * 1024 * 1024 * 1024
# Standard-library workers bundled with the application (no third-party code), run with the system Python.
WORKERS = {name: Path(__file__).parent / 'workers' / f'{name}.py' for name in ('whatsmyname', 'leaks', 'websearch')}
# Concurrent site checkers need more descriptors and threads than the default sandbox limits. RLIMIT_NPROC
# counts every thread of the host user; RLIMIT_DATA and RLIMIT_AS count each thread's stack and malloc arena.
CRAWLER = {'files': 1024, 'processes': 8192, 'address_space': 16 * 1024 * 1024 * 1024,
           'data_limit': 4 * 1024 * 1024 * 1024}


def sites(context: str | None) -> list[str]:
    """Platforms named by the investigator; empty means the engine's default coverage."""
    names = [name.strip() for name in (context or '').split(',') if name.strip()]
    if len(names) > 20 or not all(SITE.fullmatch(name) for name in names):
        raise ValueError('Lista de plataformas no válida (máximo 20 nombres oficiales).')
    return names


def _binary(engine: str) -> tuple[Path, dict[Path, str]]:
    if engine in PYPI:
        root = venv(engine).resolve(strict=True)
        return root / 'bin' / engine, {root: str(root)}
    if engine == 'spiderfoot':
        if not SPIDERFOOT_SHARE.is_dir():
            raise FileNotFoundError('spiderfoot')
        return Path('/usr/bin/spiderfoot'), {SPIDERFOOT_SHARE: str(SPIDERFOOT_SHARE)}
    if engine == 'exiftool':
        path = executable(engine).resolve(strict=True)
        return Path('/ig/exiftool'), {path: '/ig/exiftool', path.parent / 'lib': '/ig/lib'}
    path = executable(engine).resolve(strict=True)
    return Path('/ig/phoneinfoga'), {path: '/ig/phoneinfoga'}


def _version(engine: Engine, sandbox: Sandbox) -> tuple[str | None, str | None]:
    if engine.id in WORKERS:
        if sandbox.error:
            return None, sandbox.error
        if not WORKERS[engine.id].is_file() or engine.id == 'whatsmyname' and not WMN_DATA.is_file():
            return None, 'Motor no instalado; ejecuta ./inspector-g repair.'
        return engine.pin, None
    if engine.id == 'phonenumbers':
        version, path = _package()
        if version != engine.pin or path is None or sandbox.error:
            return version, sandbox.error or 'Instala la versión fijada de Phonenumbers.'
        result = sandbox.run([str(PYTHON), '-I', '-c',
                              'import sys; sys.path.insert(0,"/ig-deps"); import phonenumbers as p; print(p.__version__)'],
                             binds={path: '/ig-deps/phonenumbers'}, timeout=4, maximum=8192)
        if result.state == 'exited' and result.code == 0 and result.out.strip().decode('ascii') == version:
            return version, None
        return version, 'El motor no pudo cargar dentro del entorno aislado.'
    try:
        binary, binds = _binary(engine.id)
    except (OSError, ValueError):
        return None, 'Motor no instalado; ejecuta ./inspector-g repair.'
    if sandbox.error:
        return None, sandbox.error
    if engine.id in ('holehe', 'ghunt', 'h8mail', 'ignorant'):
        # These CLIs have no version flag: the pinned distribution metadata is the version; importing the package
        # offline proves the installation loads (their CLIs contact the network on start).
        site = next(venv(engine.id).glob(f'lib/python3*/site-packages/{PYPI[engine.id][0]}-*.dist-info'), None)
        version = site.name.split('-')[1].removesuffix('.dist') if site else None
        result = sandbox.run([str(binary.parent / 'python'), '-c', f'import {engine.id}'], binds=binds, timeout=30,
                             maximum=65536, address_space=PYTHON_SPACE)
        ok = result.code == 0 and version == engine.pin
        return version, None if ok else 'La versión instalada no coincide con la fijada o no inicia.'
    flag = {'exiftool': '-ver', 'phoneinfoga': 'version', 'spiderfoot': '-V'}.get(engine.id, '--version')
    limit = GO_ADDRESS_SPACE if engine.id == 'phoneinfoga' else PYTHON_SPACE if engine.network else 512 * 1024 * 1024
    result = sandbox.run([str(binary), flag], binds=binds, timeout=20, maximum=8192, address_space=limit)
    match = re.search(rb'(?<![\d.])(\d+\.\d+(?:\.\d+)?)(?![\d.])', result.out)
    version = match[1].decode() if match and result.code == 0 else None
    return version, (None if version == engine.pin else 'La versión instalada no coincide con la fijada o no inicia.')


_VERSIONS: dict[tuple, tuple[str | None, str | None]] = {}


def _cached_version(engine: Engine, sandbox: Sandbox, refresh: bool) -> tuple[str | None, str | None]:
    # Probing starts each engine inside the sandbox; the result only changes when the installation changes.
    try:
        binary = (WORKERS[engine.id] if engine.id in WORKERS else Path(__file__) if engine.id == 'phonenumbers'
                  else _binary(engine.id)[0])
        stamp = binary.resolve().stat().st_mtime_ns
    except (OSError, ValueError):
        stamp = None
    key = (engine.id, stamp, sandbox.error)
    if refresh or key not in _VERSIONS:
        _VERSIONS[key] = _version(engine, sandbox)
    return _VERSIONS[key]


def inventory(sandbox: Sandbox, refresh: bool = False) -> list[dict]:
    rows = []
    for engine in ENGINES.values():
        try:
            version, reason = (None, engine.reason) if engine.reason else _cached_version(engine, sandbox, refresh)
        except (OSError, UnicodeError):
            version, reason = None, 'No se pudo verificar el motor en el entorno aislado.'
        rows.append({'id': engine.id, 'name': engine.name, 'input_types': engine.kinds, 'pin': engine.pin,
                     'version': version, 'available': reason is None, 'blocked': bool(engine.reason or sandbox.error),
                     'reason': reason, 'network': engine.network, 'cost': 'free' if not engine.reason else None})
    return rows


def run(engine: str, sandbox: Sandbox, value: str, context: str | None, cancel: Event,
        *, file: Path | None = None, credentials=None, preferences=None) -> Result:
    if engine == 'phonenumbers':
        version, path = _package()
        if version != PHONE_VERSION or path is None:
            raise FileNotFoundError('Phonenumbers')
        return sandbox.run([str(PYTHON), '-I', '-c', PHONE_WORKER, value, context or ''],
                           binds={path: '/ig-deps/phonenumbers'}, cancel=cancel)
    if engine in WORKERS:
        binds = {WORKERS[engine]: '/ig/worker.py'}
        args = [value]
        if engine == 'whatsmyname':
            binds[WMN_DATA] = '/ig/wmn-data.json'
            args = ['/ig/wmn-data.json', value, '1' if preferences and preferences.wmn_nsfw else '0']
        return sandbox.run([str(PYTHON), '-I', '/ig/worker.py', *args], binds=binds, cancel=cancel, network=True,
                           timeout=600 if engine == 'whatsmyname' else 90, **CRAWLER)
    binary, binds = _binary(engine)
    if engine == 'exiftool' and file is not None:
        binds[file] = '/work/input'
        return sandbox.run([str(binary), '-j', '-G1', '-n', '/work/input'], binds=binds, cancel=cancel)
    if engine == 'ignorant' or engine == 'phoneinfoga' and not value.startswith('+'):
        import phonenumbers
        try:
            number = phonenumbers.parse(value, context or None)
        except phonenumbers.NumberParseException as error:
            raise ValueError('Número de teléfono no interpretable.') from error
    if engine == 'phoneinfoga':
        if not value.startswith('+'):
            # PhoneInfoga only accepts international format; the region typed or from Configuración completes it.
            value = phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)
        return sandbox.run([str(binary), 'scan', '--number', value, '--disable', 'googlesearch',
                            '--disable', 'googlecse', '--disable', 'numverify', '--disable', 'ovh'],
                           binds=binds, cancel=cancel, address_space=GO_ADDRESS_SPACE)
    if engine == 'sherlock':
        # Without a platform list Sherlock checks every site it knows.
        args = ['--print-found', '--no-txt', '--timeout', '15']
        for name in sites(context):
            args += ['--site', name]
        return sandbox.run([str(binary), *args, '--', value], binds=binds, cancel=cancel, network=True,
                           timeout=900, **CRAWLER)
    if engine == 'maigret':
        args = ['--no-progressbar', '--no-color', '--no-recursion', '--timeout', '15', '--retries', '1']
        named = sites(context)
        for name in named:
            args += ['--site', name]
        if not named:
            args += ['--top-sites', str(preferences.maigret_top_sites if preferences else 500)]
        return sandbox.run([str(binary), *args, value], binds=binds, cancel=cancel, network=True,
                           timeout=900, **CRAWLER)
    if engine == 'spiderfoot':
        return sandbox.run([str(binary), '-s', value, '-m', ','.join(SPIDERFOOT_MODULES), '-o', 'json', '-q'],
                           binds=binds, cancel=cancel, network=True, timeout=300, address_space=PYTHON_SPACE)
    if engine == 'holehe':
        return sandbox.run([str(binary), '--only-used', '--no-color', '--no-clear', '-NP', value], binds=binds,
                           cancel=cancel, network=True, timeout=240, address_space=PYTHON_SPACE)
    if engine == 'ignorant':
        return sandbox.run([str(binary), '--only-used', '--no-color', '--no-clear', str(number.country_code),
                            str(number.national_number)], binds=binds, cancel=cancel, network=True, timeout=240,
                           address_space=PYTHON_SPACE)
    if engine in ('ghunt', 'h8mail'):
        with tempfile.TemporaryDirectory(dir=sandbox.data) as work:
            out = Path(work)
            writable = {out: '/out'}
            if engine == 'ghunt':
                if credentials is None or not credentials.ghunt_ready():
                    raise CredentialsMissing('Configura las credenciales de GHunt en Herramientas locales.')
                writable[credentials.ghunt_home / '.malfrats'] = '/tmp/.malfrats'
                args = ['email', value, '--json', '/out/result.json']
            else:
                args = ['-t', value, '-j', '/out/result.json']
                if credentials:
                    args += ['-c', '/out/' + credentials.h8mail_config(out).name]
            result = sandbox.run([str(binary), *args], binds=binds, writable=writable, cancel=cancel, network=True,
                                 timeout=300, address_space=PYTHON_SPACE)
            saved = out / 'result.json'
            data = saved.read_bytes()[:2 * 1024 * 1024] if saved.is_file() else b''
            return Result(data, result.err, result.state, result.code)
    raise ValueError('Motor no permitido.')


class CredentialsMissing(ValueError):
    pass


SITE_LINE = re.compile(r'^\[\+\] ([a-z0-9][a-z0-9.-]{0,80}\.[a-z]{2,24})$', re.M)
# h8mail entries that only name a breach or source; passwords, hashes, usernames, IPs and related data are never kept.
H8MAIL_KEEP = re.compile(r'^(?:[A-Z]+_SOURCE|HIBP3|HIBP3_PASTE|LEAKLOOKUP_PUB|WLI_PUB_SRC)$')


def accounts(result: Result) -> tuple[list[str], bool]:
    text = result.out.decode('utf-8', 'replace')
    found = sorted(set(SITE_LINE.findall(text)))
    return found, result.code == 0 and not found and 'websites checked' in text


def google_account(result: Result) -> tuple[list[dict], bool]:
    try:
        data = json.loads(result.out or b'{}')
    except (ValueError, RecursionError):
        return [], False
    profile = (data.get('PROFILE_CONTAINER') or {}).get('profile') if isinstance(data, dict) else None
    if not isinstance(profile, dict) or not re.fullmatch(r'\d{5,30}', str(profile.get('personId', ''))):
        return [], result.code == 0 and bool(result.out)
    names = profile.get('names') or {}
    name = next((item.get('fullname') for item in names.values() if isinstance(item, dict) and item.get('fullname')), None)
    return [{'gaia': str(profile['personId']), 'name': str(name)[:120] if name else None}], False


def breaches(result: Result) -> tuple[list[str], bool]:
    try:
        targets = json.loads(result.out or b'{}').get('targets', [])
    except (ValueError, AttributeError, RecursionError):
        return [], False
    found = set()
    for target in targets if isinstance(targets, list) else []:
        for group in target.get('data', []) if isinstance(target, dict) else []:
            for item in group if isinstance(group, list) else []:
                kind, _, value = str(item).partition(':')
                if H8MAIL_KEEP.match(kind) and 0 < len(value) <= 200 and value.isprintable():
                    found.add(value.strip())
    return sorted(found), result.code == 0 and not found and bool(result.out)


def profiles(result: Result) -> tuple[list[dict], bool]:
    """Public profile references only; extended data printed by the engine is not kept."""
    text = result.out.decode('utf-8', 'replace').replace('\r', '\n')
    found = [{'site': site.strip(), 'url': url} for site, url in PROFILE_LINE.findall(text)]
    negative = not found and result.code == 0 and ('Search completed' in text or 'returned 0 accounts' in text
                                                   or '[-]' in text)
    return found, negative


def dns(result: Result, target: str) -> tuple[list[dict], bool]:
    try:
        events = json.loads(result.out or b'[]')
    except (ValueError, RecursionError):
        return [], False
    if not isinstance(events, list):
        return [], False
    kept = sorted({(e['type'], e['data']) for e in events if isinstance(e, dict) and e.get('module') in SPIDERFOOT_MODULES
                   and e.get('type') in ('IP Address', 'IPv6 Address', 'Internet Name', 'Domain Name')
                   and isinstance(e.get('data'), str) and len(e['data']) <= 253 and e['data'] != target})
    return [{'type': kind, 'value': value} for kind, value in kept], result.code == 0 and not kept


def _json(result: Result) -> dict | None:
    try:
        data = json.loads(result.out)
    except (UnicodeError, ValueError, RecursionError):
        return None
    return data if isinstance(data, dict) else None


def wmn_profiles(result: Result) -> tuple[list[dict], bool]:
    data = _json(result)
    if data is None or not data.get('checked'):
        return [], False
    found = [{'site': str(item['site'])[:80], 'url': str(item['url'])} for item in data.get('found', [])
             if isinstance(item, dict) and str(item.get('url', '')).startswith(('https://', 'http://'))]
    return found, not found


def leak_sources(result: Result) -> tuple[list[dict], bool]:
    data = _json(result)
    if data is None or not data.get('checked'):
        return [], False
    found = [{'name': str(item['name'])[:120], 'date': str(item['date'])[:20] if item.get('date') else None,
              'via': [str(via) for via in item.get('via', [])][:2]}
             for item in data.get('sources', []) if isinstance(item, dict) and item.get('name')]
    return found, not found


def web_results(result: Result) -> tuple[list[dict], bool, bool]:
    """Results, valid negative and whether the search engine blocked the query."""
    data = _json(result)
    if data is None:
        return [], False, False
    if data.get('state') == 'blocked':
        return [], False, True
    found = [item for item in data.get('results', []) if isinstance(item, dict)
             and str(item.get('url', '')).startswith(('https://', 'http://'))]
    return found, data.get('state') == 'ok' and not found, False


def fields(engine: str, result: Result) -> tuple[dict | None, bool]:
    """Return allowlisted fields and whether output is a valid negative result."""
    if engine == 'phoneinfoga':
        text = result.out.decode('utf-8', 'replace')
        if result.code == 1 and result.err.strip() in (b'given phone number is not valid', b'invalid country code'):
            return None, True
        if 'Results for local\n' not in text or '1 scanner(s) succeeded' not in text:
            return None, False
        block = text.split('Results for local\n', 1)[1].split('\n\n', 1)[0]
        kept = {key: value for line in block.splitlines() if ': ' in line
                for key, value in [line.split(': ', 1)] if key in ('E164', 'International', 'Country')}
        e164 = kept.get('E164', '')
        if not re.fullmatch(r'\+\d{5,15}', e164) or any(len(value) > 80 for value in kept.values()):
            return None, False
        return {'e164': e164, **{key.lower(): value for key, value in kept.items() if key != 'E164'}}, False
    try:
        raw = json.loads(result.out)
    except (UnicodeError, ValueError, RecursionError):
        return None, False
    if engine == 'phonenumbers' and isinstance(raw, dict):
        if raw.get('status') == 'invalid':
            return None, True
        if not isinstance(raw.get('e164'), str) or not re.fullmatch(r'\+\d{5,15}', raw['e164']):
            return None, False
        return {key: raw[key] for key in ('e164', 'country', 'country_code', 'line_type', 'time_zones') if key in raw}, False
    if engine == 'exiftool' and isinstance(raw, list) and raw and isinstance(raw[0], dict):
        row = raw[0]
        if any(key.split(':')[-1] == 'Error' for key in row):
            return None, False
        kept = {key: value for key, value in row.items() if key in EXIF_FIELDS and
                (isinstance(value, (int, float)) or isinstance(value, str) and len(value) <= 100)}
        return kept or None, not kept
    return None, False
