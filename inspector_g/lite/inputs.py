import ipaddress
import math
import re
from urllib.parse import urlsplit

from fastapi import HTTPException

from .db import Scope

TYPES = {
    'alias': ('Alias', ('people',)),
    'name': ('Nombre', ('people',)),
    'email': ('Correo electrónico', ('people', 'companies')),
    'phone': ('Teléfono', ('people', 'companies')),
    'domain': ('Dominio web', ('people', 'companies')),
    'file': ('Archivo / metadatos', ('people', 'companies')),
    'image': ('Imagen', ('people', 'companies')),
    'company_name': ('Razón social', ('companies',)),
    'ip': ('IP / infraestructura', ('companies',)),
    'company_registry': ('Registro mercantil', ('companies',)),
    'url': ('URL', ('people', 'companies')),
    'location': ('Ubicación', ('people', 'companies')),
}
LABEL = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z')
FILE_KEY = re.compile(r'[0-9a-f]{32}\Z')
EMAIL_LOCAL = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*\Z")
COORDINATES = re.compile(r'([+-]?(?:\d+(?:\.\d+)?|\.\d+))\s*[,;]\s*([+-]?(?:\d+(?:\.\d+)?|\.\d+))\Z')


def hostname(value: str) -> str:
    lowered = value.removesuffix('.').encode('idna').decode('ascii').lower()
    if len(lowered) > 253 or not all(LABEL.fullmatch(label) for label in lowered.split('.')):
        raise ValueError('hostname')
    return lowered


def http_url(value: str) -> str:
    if any(ch.isspace() or ord(ch) < 32 for ch in value) or '\\' in value:
        raise ValueError('URL')
    url = urlsplit(value)
    if url.scheme not in ('http', 'https') or not url.hostname or url.username is not None:
        raise ValueError('URL')
    if url.port is not None and not 1 <= url.port <= 65535:
        raise ValueError('puerto')
    if ':' in url.hostname:
        ipaddress.IPv6Address(url.hostname)
    else:
        hostname(url.hostname)
    return value


def valid_input(kind: str, scope: Scope, value: str, context: str | None) -> str:
    if kind not in TYPES or scope not in TYPES[kind][1]:
        raise HTTPException(422, 'El tipo de dato no corresponde al ámbito seleccionado.')
    value = value.strip()
    if not value or len(value) > (2048 if kind == 'url' else 300) or any(ord(c) < 32 for c in value):
        raise HTTPException(422, 'Indica un dato inicial válido.')
    try:
        match kind:
            case 'email':
                local, sep, domain = value.rpartition('@')
                if not sep or len(value) > 254 or len(local) > 64 or not EMAIL_LOCAL.fullmatch(local):
                    raise ValueError('email')
                normalized = hostname(domain)
                if '.' not in normalized:
                    raise ValueError('domain')
                value = f'{local}@{normalized}'
            case 'phone':
                if not re.fullmatch(r'\+?[0-9 ().-]+', value):
                    raise ValueError('phone')
                value = re.sub(r'[ ().-]', '', value)
                if not re.fullmatch(r'\+?[0-9]{5,15}', value):
                    raise ValueError('phone')
                if not value.startswith('+') and (not context or not re.fullmatch('[A-Z]{2}', context)):
                    raise HTTPException(422, 'Indica la región de numeración (por ejemplo, ES).')
            case 'domain':
                value = hostname(value)
                if '.' not in value:
                    raise ValueError('domain')
            case 'url':
                value = http_url(value)
            case 'ip':
                if '%' in value:
                    raise ValueError('IP con zona de interfaz')
                value = str(ipaddress.ip_address(value))
            case 'file' | 'image':
                if not FILE_KEY.fullmatch(value):
                    raise ValueError('archivo')
            case 'company_name' | 'company_registry':
                if not context or not context.strip() or len(context) > 100 or not context.isprintable():
                    raise HTTPException(422, 'Indica la jurisdicción de la organización.')
            case 'location':
                if coordinates := COORDINATES.fullmatch(value):
                    lat, longitude = map(float, coordinates.groups())
                    if not math.isfinite(lat) or not math.isfinite(longitude) or abs(lat) > 90 or abs(longitude) > 180:
                        raise ValueError('coordenadas')
    except (ValueError, UnicodeError) as error:
        raise HTTPException(422, f'{TYPES[kind][0]}: formato no válido.') from error
    return value
