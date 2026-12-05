#!/usr/bin/env python3
"""One-time public baseline migration and reproducibility verifier (never run at startup)."""

import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from os import environ
from pathlib import Path
import re
import sqlite3
from types import SimpleNamespace
import subprocess
import sys
import unicodedata
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from inspector_g.lite.knowledge_documents import Catalog, Methodology, Template, render, url  # noqa: E402

BASELINE = "1a172dba128d2f8ee06391cbb466567607bb6f41"
CATALOG = "catalog/catalog.json"
ASSETS = {kind: f"inspector_g/data/assets/OSINT-{name}.md" for kind, name in (
    ("index", "indice-de-cobertura"), ("people", "personas-ES"), ("companies", "empresas-ES"),
)}
SCOPES = ("people", "companies")
COST_ALIASES = {"gratis": "free", "gratuito": "free", "gratuita": "free", "freemium": "freemium", "de pago": "paid"}
ADAPTERS = {name.casefold(): name.casefold() for name in (
    "Sherlock", "Maigret", "SpiderFoot", "ExifTool", "Phonenumbers", "Holehe", "GHunt", "h8mail", "PhoneInfoga", "Ignorant", "Maltego",
)}
ADAPTER_TYPES = {
    "sherlock": ["alias"], "maigret": ["alias"], "spiderfoot": ["domain", "ip"], "exiftool": ["file", "image"],
    "phonenumbers": ["phone"], "holehe": ["email"], "ghunt": ["email"], "h8mail": ["email"],
    "phoneinfoga": ["phone"], "ignorant": ["email"], "maltego": ["domain"],
}
ROUTE_TYPES = {
    "nombre-y-apellidos": ["name"], "alias": ["alias"], "correo-electronico-publico": ["email"],
    "telefono-de-contacto-divulgado": ["phone"], "fotografia-o-avatar-publico": ["image"],
    "url-de-perfil-o-publicacion": ["url"], "empresa-cargo-o-centro-educativo": ["company_name", "company_registry"],
    "documento-dominio-o-web-personal": ["file", "domain", "url"], "organizacion": ["company_name", "company_registry"],
    "infraestructura-publica": ["domain", "ip", "url"], "exposicion-publica-y-avisos-autorizados": ["alias", "email", "domain"],
    "unir-las-piezas-y-entregar": [],
}
STEP_LABELS = {
    "first_step": "Primera consulta", "zero_results": "Si no hay resultados", "separate_candidates": "Separar candidatos",
    "switch_route": "Orientación siguiente", "corroborate": "Corroborar el hallazgo", "stop": "Cuándo detenerse",
}


# Baseline sources preserved in the project (no Git required), pinned by their SHA-256 at the baseline commit.
SOURCE_FILES = {CATALOG: "docs/knowledge-sources/legacy-catalog-1a172db.json"}
SOURCE_SHA256 = {
    CATALOG: "bc12cc22c4e250aaedb76c2a44a671d9487437b4d1b704f08f67e07f84953c93",
    "inspector_g/data/assets/OSINT-empresas-ES.md": "4b0d527a5554b3eb6b4099b19000156e00527ae513ee31e8694d25b10ad2455c",
    "inspector_g/data/assets/OSINT-indice-de-cobertura.md": "e1adfc52d050b46f2767fa5883c635f79b94f2012e200dfa435416e9584cdb29",
    "inspector_g/data/assets/OSINT-personas-ES.md": "77fc86a91f43572af91b008ef3aa97fefdf69c2451380842db92782d3ec2d132",
}


def original(path):
    data = (ROOT / SOURCE_FILES.get(path, path)).read_bytes()
    if path in SOURCE_SHA256 and sha256(data).hexdigest() != SOURCE_SHA256[path]:
        raise SystemExit(f"Fuente de migración alterada: {path}")
    return data


def as_text(raw):
    return raw.decode("utf-8")


def scoped(scope, control_id):
    return f"{scope}-{control_id}"


def category_id(scope, name):
    digest = sha256(name.encode("utf-8")).hexdigest()[:16]
    return f"{scope}-category-{digest}"


def index(rows, *keys):
    return {tuple(row[key] for key in keys): row for row in rows}


def tri(value):
    return {"yes": True, "no": False}.get(value)


def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text).casefold() if not unicodedata.combining(c))


def compatible(category, scope):
    words = normalize(category)
    terms = [
        ("alias|cuenta|repositorio", "alias"), ("correo|exposicion ya notificada", "email"),
        ("telefono|numeracion|llamadas|numeros comerciales|un numero", "phone"),
        ("dominio|dns|analitic|infraestructura", "domain"), ("infraestructura", "ip"),
        ("imagen|facial", "image"), ("metadatos|copias de trabajo", "file"),
        ("lugar publico|inmuebles", "location"), ("publicacion|tecnologias|visibilidad limitada", "url"),
        ("sociedades|mercantiles|contratos|organizacion|comercial y laboral|contacto profesional", "company_name"),
        ("sociedades|mercantiles", "company_registry"), ("nombres|onomastica|personas|electorales", "name"),
    ]
    return list(dict.fromkeys(kind for pattern, kind in terms if re.search(pattern, words)
                              and (scope == "companies" or kind != "company_registry")))


def check_local(path, tables):
    """Print table names and counts only; never export private local values."""
    if not path.is_file():
        return []
    differences = []
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        for name, table in sorted(tables.items()):
            columns = ', '.join(f'"{column}"' for column in table["columns"])
            frozen = Counter(map(tuple, table["rows"]))
            try:
                observed = Counter(db.execute(f'SELECT {columns} FROM "{name}"'))
            except sqlite3.Error:
                differences.append(f"{name}: esquema local no comparable")
                continue
            if observed != frozen:
                differences.append(f"{name}: {sum((observed - frozen).values())} nuevas/modificadas; "
                                   f"{sum((frozen - observed).values())} ausentes/modificadas")
    return differences


def matching(text, entries):
    spellings = defaultdict(set)
    by_id = {}
    for entry in entries:
        control_id = entry["id"].split("-", 1)[1]
        by_id[control_id] = entry
        for name in [entry["name"], *entry["aliases"]]:
            spellings[name].add(control_id)
            for variant in re.split(r" / | · ", name):
                if len(variant) > 2 and variant[0].isupper():
                    spellings[variant].add(control_id)
                    dotted = re.fullmatch(r"([A-Z][\w-]{2,})\.[a-z]{2,}", variant)
                    if dotted:
                        spellings[dotted[1]].add(control_id)
                    acronym = re.match(r"^([A-ZÁÉÍÓÚÑ]{3,})\s", variant)
                    if acronym:
                        spellings[acronym[1]].add(control_id)
    for control_id in by_id:
        spellings[f"ID {control_id}"].add(control_id)
    names = sorted((name for name, ids in spellings.items() if len(ids) == 1), key=lambda name: (-len(name), name))
    pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, names)) + r")(?!\w)")
    result = {}
    for match in pattern.finditer(text):
        control_id, = spellings[match[0]]
        entry = by_id[control_id]
        result.setdefault(control_id, {"id": entry["id"], "name": entry["name"], "mention": match[0]})
    return list(result.values())


def migrate(sources):
    tables = json.loads(sources[CATALOG])["tables"]
    data = {name: [dict(zip(body["columns"], row, strict=True)) for row in body["rows"]] for name, body in tables.items()}
    globals_ = index(data["entries"], "control_id")
    edits = index(data["card_edits"], "scope", "control_id")
    settings = index(data["scope_settings"], "scope", "control_id")
    queries = index(data["query_templates"], "control_id")
    modalities = index(data["entry_modalities"], "control_id", "modality")
    overrides = index(data["scope_modalities"], "scope", "control_id", "modality")
    aliases, notes = defaultdict(list), defaultdict(list)
    for row in data["entry_aliases"]:
        aliases[row["control_id"]].append(row["alias"])
    for row in data["entry_notes"]:
        notes[row["control_id"]].append(f"{row['section']} · {row['mention']}: {row['reason']} ({row['evidence']})")
    categories, entries, annotations = {}, [], []
    for original_card in data["scope_entries"]:
        card = original_card.copy()
        scope, cid = card["scope"], card["control_id"]
        key = (scope, cid)
        identifier = scoped(*key)
        for field, value in edits.get(key, {}).items():
            if value is not None:
                card[field] = value
        category = category_id(scope, card["category"])
        categories[category] = {"id": category, "scope": scope, "name": card["category"]}
        setting = settings.get(key, {})
        stable_name = globals_[(cid,)]["name"]
        names = sorted(set([*aliases[cid], stable_name]) - {card["name"], ""})
        official = card["url"] or None
        if official:
            try:
                url(official)
            except ValueError:
                annotations.append({"id": identifier, "field": "url", "reason": "URL heredada no apta como enlace HTTP(S)"})
                official = None
        adapter = ADAPTERS.get(stable_name.casefold()) or ADAPTERS.get(card["name"].casefold())
        if adapter is None and cid == "999" and stable_name == "Maigret":
            adapter = "maigret"
        query = queries.get((cid,))
        template = None
        if query and not adapter:
            try:
                candidate = Template(input_type=query["data_type"], url=query["url_template"])
                if not official or urlsplit(query["url_template"]).hostname.removeprefix("www.") != urlsplit(official).hostname.removeprefix("www."):
                    raise ValueError("El host de la plantilla no coincide con la fuente oficial")
                template = candidate.model_dump()
            except ValueError:
                annotations.append({"id": identifier, "field": "template", "reason": "Sin destino oficial coincidente; solo procedencia"})
        types = ADAPTER_TYPES[adapter] if adapter else compatible(card["category"], scope)
        if template and template["input_type"] not in types:
            types = [*types, template["input_type"]]
        state = setting.get("status")
        verification = setting.get("status_note") or card["verification"] or ""
        verified = setting.get("status_changed_at")
        if not verified and state == "tested" and original_card["source_sha256"] == sha256(sources[ASSETS[scope]]).hexdigest():
            dated = re.search(r"Fecha de comprobación: (\d{4}-\d{2}-\d{2})", as_text(sources[ASSETS[scope]]))
            verified = dated[1] if dated else None
        if verified:
            try:
                verified = date.fromisoformat(verified[:10]).isoformat()
            except ValueError:
                verified = None
        if state == "tested" and (not verified or not verification):
            annotations.append({"id": identifier, "field": "status", "reason": "Prueba histórica sin fecha/fuente verificables; no se presupone que funciona"})
        web = overrides.get((*key, "web"), modalities.get((cid, "web"), {}))
        if web.get("removed"):
            web = {}
        raw_geo = web.get("coverage")
        geo = raw_geo if raw_geo in {"global", "spain", "us_only", "restricted"} else "restricted" if raw_geo == "eu" else None
        spain = tri(web.get("spain_access"))
        if geo in {"global", "spain"} and spain is not True or geo == "us_only" and spain is not False:
            geo = None
        cost = card["cost_class"] if card["cost_class"] in {"free", "freemium", "paid"} else None
        cost = cost or COST_ALIASES.get((card["cost"] or "").strip().casefold())
        entries.append({
            "id": identifier, "scope": scope, "category_id": category, "name": card["name"], "aliases": names,
            "description": card["input_output"] or "", "url": official,
            "url_note": "" if official else "El catálogo de origen no registró un enlace oficial utilizable.",
            "cost": cost, "status": "broken" if state == "broken" else "working" if state == "tested" and verified and verification else None,
            "geography": geo, "spain_available": spain, "account_required": tri(web.get("account_required")),
            "api_key_required": tri(web.get("key_required")), "integration": "internal" if adapter else "external", "adapter_id": adapter,
            "input_types": types, "instructions": "", "favorite": bool(setting.get("favorite")),
            "hidden": setting.get("visibility_override") == 0, "template": template, "verified_on": verified,
            "verification_kind": "own" if state == "tested" and verified else "documented" if verification else None,
            "verification_note": verification,
            "notes": "\n".join(filter(None, [card.get("general_notes"), card["access"], *notes[cid]])),
        })
    additions = []
    approved = [
        ("phonenumbers", "Phonenumbers", "https://github.com/daviddrysdale/python-phonenumbers",
         "Interpretar un número y su operador", "Validación y metadatos de numeración locales; no identifican al titular."),
        ("holehe", "Holehe", "https://github.com/megadose/holehe",
         "Consultar registros de exposición ya notificada", "Integración bloqueada: el inventario histórico la excluye de la ruta pasiva."),
        ("ghunt", "GHunt", "https://github.com/mxrch/GHunt",
         "Consultar registros de exposición ya notificada", "Integración bloqueada: no hay interfaz autorizada verificada para esta aplicación."),
        ("h8mail", "h8mail", "https://github.com/khast3x/h8mail",
         "Consultar registros de exposición ya notificada", "Integración bloqueada: no se accede a credenciales ni corpus de filtraciones."),
        ("ignorant", "Ignorant", "https://github.com/megadose/ignorant",
         "Consultar registros de exposición ya notificada", "Integración bloqueada: no hay interfaz autorizada verificada para esta aplicación."),
    ]
    for scope in SCOPES:
        for adapter, name, official, category, purpose in approved:
            control_id = "081" if adapter == "holehe" else adapter
            identifier = scoped(scope, control_id)
            entries.append({
                "id": identifier, "scope": scope, "category_id": category_id(scope, category), "name": name,
                "aliases": [], "url": official, "description": purpose, "integration": "internal",
                "adapter_id": adapter, "input_types": ADAPTER_TYPES[adapter],
                "cost": "free" if adapter == "phonenumbers" else None,
                "verification_note": "Referencia oficial del proyecto: " + official,
                "notes": "\n".join(notes[control_id]),
            })
            additions.append({"id": identifier, "source": official,
                              "reason": "Capacidad local aprobada en Lite" if adapter == "phonenumbers"
                              else "Requisito de Lite documentado; integración bloqueada"})
    guidance = {row["scope"]: row["text"] for row in data["methodology_guidance"]}
    steps = defaultdict(list)
    entries_by_scope = {scope: [entry for entry in entries if entry["scope"] == scope] for scope in SCOPES}
    for step in sorted(data["methodology_steps"], key=lambda row: row["position"]):
        key = step["step_key"]
        label = step["label"] or STEP_LABELS[key]
        text = step["text"]
        steps[(step["scope"], step["route_key"])].append({
            "id": key, "title": label, "objective": label, "actions": text,
            "tools": matching(text, entries_by_scope[step["scope"]]),
            "expected": text if key == "corroborate" else "",
            "next": text if key in {"switch_route", "zero_results", "stop"} else "",
        })
    routes = [{"id": row["route_key"], "scope": row["scope"], "title": row["title"], "guidance": row["guidance"],
               "input_types": ROUTE_TYPES[row["route_key"]], "steps": steps[(row["scope"], row["route_key"])]}
              for row in sorted(data["methodology_routes"], key=lambda row: (row["scope"], row["position"]))]
    for scope in SCOPES:
        routes.append({"id": "ubicacion", "scope": scope, "title": "Ubicación", "input_types": ["location"],
                       "guidance": "Trabaja solo con fuentes públicas legítimas y no presupongas la presencia de una persona o empresa.",
                       "steps": [
                           {"id": "identificar", "title": "Precisar el lugar", "objective": "Distinguir lugares homónimos",
                            "actions": "Registra la referencia original y contrasta dirección, municipio o coordenadas con cartografía pública pertinente.",
                            "expected": "Ubicación candidata con referencia y fecha; anota si sigue siendo ambigua."},
                           {"id": "contrastar", "title": "Contrastar la vinculación", "objective": "Distinguir lugar y atribución",
                            "actions": "Contrasta una segunda fuente independiente. Si se afirma una vinculación, conserva la evidencia que la nombra de forma explícita.",
                            "expected": "Evidencia independiente o limitación documentada.", "next": "Si no hay respaldo, deja la vinculación pendiente."},
                       ]})
    # Historical migration output: the inventory still had its own categories (merged into data types later).
    legacy = {"schema_version": 1, "categories": [dict(row) for row in categories.values()], "entries": entries}
    catalog = SimpleNamespace(categories=[SimpleNamespace(**row) for row in legacy["categories"]],
                              entries=[SimpleNamespace(**row) for row in entries])
    method = Methodology(schema_version=1, guidance=guidance, routes=routes)
    coverage = coverage_map(tables, data, sources, catalog, method, annotations, additions)
    return {"catalog/tools.json": without_categories(json.dumps(legacy).encode("utf-8")), "catalog/methodology.json": render(method),
            "docs/knowledge-coverage.json": (json.dumps(coverage, ensure_ascii=False, indent=2) + "\n").encode("utf-8")}


def coverage_map(tables, data, sources, catalog, methodology, annotations, additions):
    by_id = defaultdict(list)
    for entry in catalog.entries:
        by_id[entry.id.split("-", 1)[1]].append(entry.id)
    legacy_ids = {row["control_id"] for row in data["entries"]}
    baseline_scopes = {row["control_id"] for row in data["scope_entries"]}
    notes_only = sorted(legacy_ids - baseline_scopes)
    markdown = {}
    for kind, path in ASSETS.items():
        lines = as_text(sources[path]).splitlines()
        rows = []
        for number, line in enumerate(lines, 1):
            if not line.startswith("|"):
                continue
            marker = (re.match(r"\|\s*(\d{3})\s*\|", line) if kind == "index"
                      else re.match(r"\|[^|]*\|\s*(\d{3})\s*·", line))
            if marker:
                control_id = marker[1]
                if control_id not in legacy_ids:
                    raise ValueError(f"ID histórico sin destino: {control_id}")
                destinations = (by_id[control_id] if kind == "index"
                                else [scoped(kind, control_id)] if scoped(kind, control_id) in by_id[control_id] else [])
                rows.append([number, control_id, destinations or [f"inventario:{control_id}"]])
        markdown[path] = rows
    row_map = {}
    for name in sorted(tables):
        entries = []
        for number, row in enumerate(data[name], 1):
            cid, scope = row.get("control_id"), row.get("scope")
            if cid:
                destinations = [ref for ref in by_id[cid] if scope not in SCOPES or ref.startswith(scope + "-")]
                destination = destinations or [f"inventario:{cid}"]
            elif "route_key" in row:
                destination = [f"{scope}:{row['route_key']}" + (":" + row["step_key"] if "step_key" in row else "")]
            elif name == "methodology_guidance":
                destination = [f"orientacion:{scope}"]
            else:
                destination = ["procedencia"]
            entries.append([number, *destination])
        row_map[name] = entries
    return {
        "schema_version": 1, "baseline_commit": BASELINE,
        "sources": {path: {"sha256": sha256(raw).hexdigest(), "lines": len(raw.splitlines())} for path, raw in sources.items()},
        "catalog_row_map": row_map, "markdown_line_map": markdown, "notes_only": notes_only,
        "normalizations": annotations, "lite_additions": additions,
        "counts": {scope: {"categories": sum(row.scope == scope for row in catalog.categories),
                           "entries": sum(row.scope == scope for row in catalog.entries),
                           "routes": sum(row.scope == scope for row in methodology.routes),
                           "steps": sum(len(row.steps) for row in methodology.routes if row.scope == scope)} for scope in SCOPES},
    }


def without_categories(raw: bytes) -> bytes:
    """Lite merged categories into data types: the old category name is kept as a note of each entry."""
    sys.path.insert(0, str(ROOT))
    from inspector_g.lite.knowledge_documents import Catalog, render
    data = json.loads(raw)
    names = {row["id"]: row["name"] for row in data.pop("categories", [])}
    for entry in data["entries"]:
        old = names.get(entry.pop("category_id", None))
        if old:
            note = f"Categoría original del inventario: {old}."
            entry["notes"] = (entry["notes"] + "\n" if entry.get("notes") else "") + note
    return render(Catalog.model_validate(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true", help="Generar los archivos versionables solo del commit público inicial")
    action.add_argument("--verify", action="store_true", help="Reproducir el resultado sin escribir y comparar bytes")
    default_data = Path(environ.get("INSPECTOR_G_DATA") or Path.home() / ".local/share/inspector-g").expanduser()
    parser.add_argument("--local-db", type=Path, default=default_data / "catalog.db",
                        help="SQLite antiguo para diagnóstico de diferencias de solo lectura")
    args = parser.parse_args()
    sources = {path: original(path) for path in [CATALOG, *ASSETS.values()]}
    differences = check_local(args.local_db, json.loads(sources[CATALOG])["tables"])
    local_catalog = environ.get("INSPECTOR_G_CATALOG_FILE")
    local_sources = environ.get("INSPECTOR_G_SOURCES")
    for relative, frozen in sources.items():
        tracked = ROOT / relative
        configured = (Path(local_catalog).expanduser() if relative == CATALOG and local_catalog
                      else Path(local_sources).expanduser() / tracked.name if relative != CATALOG and local_sources else tracked)
        if configured.is_file() and configured.read_bytes() != frozen:
            differences.append(f"{tracked.name}: la fuente local difiere del commit público")
    if differences:
        print("Existen cambios locales o el esquema no es comparable. No se exportan ni se versionan datos privados.", file=sys.stderr)
        for item in differences:
            print(item, file=sys.stderr)
        return 1
    outputs = migrate(sources)
    tools = next(key for key in outputs if key.endswith("tools.json"))
    outputs[tools] = without_categories(outputs[tools])
    if args.write:
        for relative, raw in outputs.items():
            (ROOT / relative).write_bytes(raw)
        return 0
    # The coverage index is static (R156); catalog and methodology are edited afterwards (R142), so for them
    # the check is that every migrated record still exists or was deliberately removed (reported, not hidden).
    static = [relative for relative in outputs if relative.startswith("docs/")]
    mismatch = [relative for relative in static
                if not (ROOT / relative).is_file() or (ROOT / relative).read_bytes() != outputs[relative]]
    if mismatch:
        print("Difiere del índice de cobertura inicial: " + ", ".join(mismatch), file=sys.stderr)
        return 1
    migrated = {row["id"] for row in json.loads(outputs[tools])["entries"]}
    current = {row["id"] for row in json.loads((ROOT / tools).read_text(encoding="utf-8"))["entries"]}
    print(f"Índice de cobertura reproducido ({len(static)} artefactos). Fichas migradas presentes: "
          f"{len(migrated & current)}/{len(migrated)}; añadidas después: {len(current - migrated)}; "
          f"eliminadas después: {len(migrated - current)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
