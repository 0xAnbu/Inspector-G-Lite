"""Validated, revisioned JSON; the last usable document exists only in memory."""

import errno
from hashlib import sha256
import json
from os import fdopen, fsync, open as os_open, close as os_close, O_DIRECTORY, O_RDONLY, replace
from pathlib import Path
import re
from tempfile import mkstemp
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints, ValidationError, field_validator, model_validator


MAX_BYTES = 8 * 1024 * 1024
Scope = Literal["people", "companies"]
Cost = Literal["free", "freemium", "paid"]
Status = Literal["working", "broken"]
Integration = Literal["internal", "external"]
Geography = Literal["global", "spain", "us_only", "restricted"]
InputType = Literal["alias", "name", "email", "phone", "domain", "file", "image", "company_name", "ip", "company_registry", "url", "location"]
Adapter = Literal["sherlock", "maigret", "spiderfoot", "exiftool", "phonenumbers", "holehe", "ghunt", "h8mail", "phoneinfoga", "ignorant", "maltego"]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}$")]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=250)]
Text = Annotated[str, StringConstraints(max_length=60_000)]
URL = Annotated[str, StringConstraints(max_length=4096)]
Date = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")]
HOST = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.I | re.ASCII)


def url(value: str):
    if re.search(r"[\x00-\x20\x7f\\]", value):
        raise ValueError("La URL contiene caracteres no permitidos")
    parsed = urlsplit(value)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or not HOST.fullmatch(parsed.hostname.encode("idna").decode("ascii"))
            or parsed.username is not None or parsed.password is not None or parsed.port == 0):
        raise ValueError("Se requiere una URL oficial HTTP(S), con dominio fijo y sin credenciales")
    return parsed


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Category(Model):
    id: Identifier
    scope: Scope
    name: Title


class Template(Model):
    input_type: InputType
    url: URL

    @model_validator(mode="after")
    def fixed_destination(self):
        token = "{" + self.input_type + "}"
        if self.input_type in {"file", "image"} or self.url.count(token) != 1:
            raise ValueError("La plantilla debe contener una variable del tipo declarado, no un archivo")
        rest = self.url.replace(token, "")
        if "{" in rest or "}" in rest:
            raise ValueError("La plantilla contiene variables no permitidas")
        parsed = url(self.url)
        if token not in parsed.path and token not in parsed.query:
            raise ValueError("La variable solo se permite en la ruta o consulta")
        return self


class Entry(Model):
    id: Identifier
    scope: Scope
    category_id: Identifier
    name: Title
    aliases: list[Title] = Field(default_factory=list, max_length=100)
    description: Text = ""
    url: URL | None = None
    url_note: Text = "No hay enlace oficial registrado."
    favorite: StrictBool = False
    hidden: StrictBool = False
    status: Status | None = None
    cost: Cost | None = None
    geography: Geography | None = None
    spain_available: StrictBool | None = None
    account_required: StrictBool | None = None
    api_key_required: StrictBool | None = None
    subscription_required: StrictBool | None = None
    integration: Integration = "external"
    adapter_id: Adapter | None = None
    input_types: list[InputType] = Field(default_factory=list, max_length=12)
    instructions: Text = ""
    template: Template | None = None
    verified_on: Date | None = None
    verification_kind: Literal["own", "documented"] | None = None
    verification_note: Text = ""
    notes: Text = ""

    @field_validator("url")
    @classmethod
    def official_url(cls, value):
        if value is not None:
            url(value)
        return value

    @field_validator("verified_on")
    @classmethod
    def calendar_date(cls, value):
        if value is not None:
            from datetime import date
            date.fromisoformat(value)
        return value

    @model_validator(mode="after")
    def consistent(self):
        if self.url is None and not self.url_note.strip():
            raise ValueError("Indica el motivo si no consta un enlace oficial")
        if self.status == "working" and not (self.verified_on and self.verification_kind and self.verification_note.strip()):
            raise ValueError("El estado Funciona requiere fecha, tipo y nota o fuente de verificación")
        if (self.geography in {"global", "spain"} and self.spain_available is not True
                or self.geography == "us_only" and self.spain_available is not False):
            raise ValueError("El acceso geográfico no concuerda con la disponibilidad desde España")
        if (self.adapter_id is not None) != (self.integration == "internal"):
            raise ValueError("Solo una herramienta interna puede declarar un adaptador registrado y debe declararlo")
        if self.template and (self.integration != "external" or self.template.input_type not in self.input_types):
            raise ValueError("La plantilla debe ser externa y su tipo tiene que figurar entre los tipos compatibles")
        unique(self.input_types, "tipos compatibles")
        unique(self.aliases, "alias")
        return self


def unique(values, label):
    seen = set()
    for value in values:
        if value in seen:
            raise ValueError(f"Hay {label} duplicados")
        seen.add(value)


class Catalog(Model):
    schema_version: Literal[1]
    categories: list[Category] = Field(max_length=1000)
    entries: list[Entry] = Field(max_length=10_000)

    @model_validator(mode="after")
    def references(self):
        unique((category.id for category in self.categories), "IDs de categoría")
        unique((entry.id for entry in self.entries), "IDs de ficha")
        unique(((row.scope, row.name.casefold()) for row in self.categories), "nombres de categoría en el ámbito")
        categories = {category.id: category.scope for category in self.categories}
        for entry in self.entries:
            if categories.get(entry.category_id) != entry.scope:
                raise ValueError(f"La categoría de {entry.id} no existe en el mismo ámbito")
        return self


class ToolReference(Model):
    id: Identifier
    name: Title
    mention: Title | None = None


class Step(Model):
    id: Identifier
    title: Title
    objective: Text = ""
    actions: Text
    tools: list[ToolReference] = Field(default_factory=list, max_length=100)
    expected: Text = ""
    next: Text = ""

    @model_validator(mode="after")
    def references(self):
        unique((tool.id for tool in self.tools), "herramientas recomendadas")
        return self


class Route(Model):
    id: Identifier
    scope: Scope
    title: Title
    input_types: list[InputType] = Field(default_factory=list, max_length=12)
    guidance: Text | None = None
    steps: list[Step] = Field(default_factory=list, max_length=500)

    @model_validator(mode="after")
    def references(self):
        unique((step.id for step in self.steps), "IDs de paso")
        unique(self.input_types, "tipos compatibles")
        return self


class Guidance(Model):
    people: Text | None = None
    companies: Text | None = None


class Methodology(Model):
    schema_version: Literal[1]
    guidance: Guidance
    routes: list[Route] = Field(max_length=1000)

    @model_validator(mode="after")
    def references(self):
        unique(((route.scope, route.id) for route in self.routes), "IDs de ruta por ámbito")
        return self


def revision(raw: bytes) -> str:
    return sha256(raw).hexdigest()


def render(document: Model) -> bytes:
    """One line per catalog record; methodology preserves route and step order."""
    data = document.model_dump()
    if not isinstance(document, Catalog):
        return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    encode = lambda value: json.dumps(value, ensure_ascii=False, separators=(", ", ": "))
    lines = ['{', '  "schema_version": 1,', '  "categories": [']
    for key in ("categories", "entries"):
        ordered = sorted(data[key], key=lambda row: row["id"])
        lines.extend("    " + encode(row) + ("," if index + 1 < len(ordered) else "")
                     for index, row in enumerate(ordered))
        if key == "categories":
            lines.extend(['  ],', '  "entries": ['])
    return ("\n".join([*lines, '  ]', '}']) + "\n").encode("utf-8")


def explain(error: ValidationError) -> str:
    issue = error.errors(include_url=False, include_input=False)[0]
    where = ".".join(map(str, issue["loc"]))
    message = str(issue.get("ctx", {}).get("error", "valor o estructura no permitidos"))
    return f"{where}: {message}" if where else message


def parse_json(raw: bytes):
    def fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("El JSON tiene claves repetidas")
        return result

    return json.loads(raw.decode("utf-8"), object_pairs_hook=fields)


def validated(model, value):
    try:
        return model.model_validate(value)
    except ValidationError as error:
        raise HTTPException(422, explain(error)) from error


def sync(fd: int):
    try:
        fsync(fd)
    except OSError as error:
        if error.errno not in {errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP}:
            raise


class Document:
    """Caller holds the router's lock for every operation, including read/modify/write."""

    def __init__(self, path: Path, model: type[Model]):
        self.path = path
        self.model = model
        self.observed: str | None = None
        self.revision: str | None = None
        self.data: Model | None = None
        self.error: str | None = None

    def refresh(self):
        try:
            with self.path.open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("El archivo supera el límite de tamaño")
            digest = revision(raw)
            if digest == self.observed:
                return
            self.observed = digest
            self.data = self.model.model_validate(parse_json(raw))
        except ValidationError as error:
            self.error = f"{self.path.name}: {explain(error)}"
        except (ValueError, RecursionError, OSError):
            self.observed = None
            self.error = f"{self.path.name}: no se puede leer o no contiene un JSON válido"
        else:
            self.revision = digest
            self.error = None

    def snapshot(self):
        self.refresh()
        return {"revision": self.revision, "data": self.data, "error": self.error}

    def require(self, expected: str | None = None):
        self.refresh()
        if self.error or self.data is None:
            raise HTTPException(409, f"El archivo está en solo lectura. {self.error or ''}")
        if expected is not None and expected != self.revision:
            raise HTTPException(409, "El archivo cambió. Recarga antes de guardar; conserva tu edición para reaplicarla.")
        return self.data

    def save(self, data: Model, expected: str):
        raw = render(data)
        if len(raw) > MAX_BYTES:
            raise HTTPException(422, "El archivo supera el límite de tamaño")
        target = self.path
        try:
            fd, name = mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
            temporary = Path(name)
            try:
                with fdopen(fd, "wb") as stream:
                    stream.write(raw)
                    stream.flush()
                    sync(stream.fileno())
                self.require(expected)
                replace(temporary, target)
                dir_fd = os_open(target.parent, O_RDONLY | O_DIRECTORY)
                try:
                    sync(dir_fd)
                finally:
                    os_close(dir_fd)
            finally:
                temporary.unlink(missing_ok=True)
        except OSError as error:
            raise HTTPException(503, "No se pudo completar la escritura del archivo; recarga para comprobar su estado.") from error
        result = self.snapshot()
        if result["error"] or result["revision"] != revision(raw):
            raise HTTPException(409, "El archivo cambió durante el guardado. Revísalo y recarga antes de volver a guardar.")
        return result
