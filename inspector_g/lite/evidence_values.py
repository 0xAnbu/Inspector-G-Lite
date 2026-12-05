"""Conservative normalization; it never requests or follows a source URL."""

import ipaddress
import json
import re
import unicodedata
from datetime import datetime, timezone
from urllib.parse import unquote_plus, urlsplit, urlunsplit

from fastapi import HTTPException

_TRACKING = {"fbclid", "gclid", "dclid", "msclkid", "mc_cid", "mc_eid", "igshid", "yclid"}
_SECRET = re.compile(r"(?:^|_)(?:passwords?|passwds?|secrets?|tokens?|credentials?|cookies?|authorization|api_?keys?|private_?keys?)(?:_|$)", re.I)
_LOG = re.compile(r"(?:^|_)(?:stderr|stdout|debug|stack_?trace|traceback|logs?)(?:_|$)", re.I)
_SENSITIVE_TEXT = re.compile(r"\b(?:bearer\s+\S+|(?:password|passwd|api[_-]?key|secret|access[_-]?token)\s*[:=]\s*\S+|-----BEGIN [^-]+PRIVATE KEY-----)", re.I)
_STRUCTURED_ASSERTION = {
    "assertion", "fact_value", "fact_type", "identifier", "resource_id", "conflict", "contradicts", "entities",
    "relations", "relationships", "resource", "profile", "alias", "person", "company", "email", "phone", "domain",
    "ip", "location", "document", "address", "name", "owner", "operator", "value",
}


def invalid(message: str) -> HTTPException:
    return HTTPException(422, message)


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text).casefold() if not unicodedata.combining(c))


def cosmetic_key(text: str | None) -> tuple[str, ...]:
    return tuple(re.findall(r"\w+", fold(text or ""), re.UNICODE))


def text(value, *, limit: int, required: bool = False) -> str | None:
    if value is None and not required:
        return None
    if not isinstance(value, str):
        raise invalid("Se esperaba un campo de texto")
    value = value.strip()
    if len(value) > limit or any(ord(char) < 32 and char not in "\r\n\t" for char in value):
        raise invalid("Campo de texto inválido o demasiado largo")
    if not value and required:
        raise invalid("Falta un campo de texto obligatorio")
    return value or None


def canonical_url(value: str | None) -> str | None:
    if value is None:
        return None
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == "\\" for c in value):
        raise invalid("URL HTTP(S) inválida")
    try:
        parts = urlsplit(value)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None or parts.password is not None:
            raise ValueError
        host = parts.hostname.encode("idna").decode("ascii").lower()
        if ":" in host:
            host = f"[{ipaddress.IPv6Address(host).compressed}]"
        elif not re.fullmatch(r"[a-z0-9.-]+", host) or host.startswith(".") or ".." in host:
            raise ValueError
        port = parts.port
    except (ValueError, UnicodeError) as exc:
        raise invalid("URL HTTP(S) inválida (sin credenciales)") from exc
    netloc = f"{host}:{port}" if port is not None and (parts.scheme, port) not in (("http", 80), ("https", 443)) else host
    query = []
    for component in parts.query.split("&") if parts.query else ():
        key = unquote_plus(component.partition("=")[0]).lower().replace("-", "_")
        if _SECRET.search(key):
            raise invalid("La URL contiene posibles credenciales")
        if key not in _TRACKING and not key.startswith("utm_"):
            query.append(component)
    if re.search(r"(?:^|[&?])(?:access_token|api_key|password)=", unquote_plus(parts.fragment), re.I):
        raise invalid("La URL contiene posibles credenciales")
    return urlunsplit((parts.scheme, netloc, parts.path or "/", "&".join(query), parts.fragment))


def serialized(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def safe_observation(value, *, mapping=False):
    """Keep structured observations, not arbitrary terminal output or credentials."""
    if mapping and not isinstance(value, dict):
        raise invalid("El resultado debe ser un objeto estructurado")
    entries = 0

    def clean(item, level):
        nonlocal entries
        entries += 1
        if entries > 4000 or level > 12:
            raise invalid("Observación demasiado grande")
        if item is None or isinstance(item, (bool, int, float)):
            return item
        if isinstance(item, str):
            if len(item) > 16000:
                raise invalid("Campo de observación demasiado largo")
            if _SENSITIVE_TEXT.search(item) or "Traceback (most recent call last):" in item:
                return None
            if item.startswith(("http://", "https://")):
                try:
                    canonical_url(item)
                except HTTPException:
                    return None
            return item
        if isinstance(item, (list, tuple)):
            return [clean(entry, level + 1) for entry in item]
        if isinstance(item, dict):
            result = {}
            for key, entry in item.items():
                if not isinstance(key, str) or not key or len(key) > 120:
                    raise invalid("Clave de observación inválida")
                parts = re.sub(r"([a-z])([A-Z])", r"\1_\2", key).replace("-", "_")
                if not _SECRET.search(parts) and not _LOG.search(parts):
                    result[key] = clean(entry, level + 1)
            return result
        raise invalid("Dato de observación no representable")

    cleaned = clean(value, 0)
    try:
        if len(serialized(cleaned).encode()) > 256 * 1024:
            raise invalid("Observación demasiado grande")
    except (ValueError, UnicodeError) as exc:
        raise invalid("Dato de observación inválido") from exc
    return cleaned


def parse_observed_at(value: str | None, default: str) -> str:
    if value is None:
        return default
    try:
        timestamp = datetime.fromisoformat(value)
        if timestamp.utcoffset() is None:
            raise ValueError
        return timestamp.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (TypeError, ValueError, OverflowError) as exc:
        raise invalid("Fecha de observación inválida: use ISO 8601 con zona horaria") from exc


def fact_key(kind: str, canonical: str | None, data: dict) -> str | None:
    if canonical and kind in {"profile", "resource"}:
        return serialized([kind, "reference", canonical])
    # Explicit, adapter-owned fact identity. A bare shared URL, name or description is never its key.
    fact_type = data.get("fact_type")
    identifier = data.get("fact_id")
    if fact_type in ("phone_numbering", "file_metadata"):
        # Same numbering or same file is one fact across engines; metadata differences stay in observations.
        resource_id = data.get("resource_id")
        if isinstance(resource_id, str) and resource_id:
            return serialized([kind, fact_type, resource_id])
    if isinstance(fact_type, str) and fact_type.strip() and isinstance(identifier, str) and identifier.strip():
        return serialized([kind, "structured", canonical, fact_type.strip(), identifier.strip()])
    return None


def assertion(data: dict) -> str:
    fields = {key: data[key] for key in _STRUCTURED_ASSERTION & data.keys() if data[key] not in (None, "", [])}
    return serialized(fields)


def source_identity(source: str) -> str:
    try:
        normalized = canonical_url(source) if source.lower().startswith(("http://", "https://")) else None
    except HTTPException:
        normalized = None
    if normalized:
        return urlsplit(normalized).hostname or normalized
    return fold(source.strip())
