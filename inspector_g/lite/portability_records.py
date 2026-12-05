"""Portable row identities and the reference rules not expressed as SQLite foreign keys."""

import hashlib
import json
import math
import re

from fastapi import HTTPException

from . import graph, reports
from .cases import EditCase, NewCase
from .db import new_id
from .evidence_values import canonical_url, safe_observation

# Dependency order. This list is also the allowlist for a case archive.
CASE_TABLES = {
    'cases': 'id=?',
    'execution_input': 'case_id=?',
    'execution': 'case_id=?',
    'evidence': 'case_id=?',
    'observation': 'evidence_id IN (SELECT id FROM evidence WHERE case_id=?)',
    'evidence_event': 'case_id=?',
    'attachment': 'evidence_id IN (SELECT id FROM evidence WHERE case_id=?)',
    'evidence_validation': 'evidence_id IN (SELECT id FROM evidence WHERE case_id=?)',
    'evidence_change': 'case_id=?',
    'graph_element': 'case_id=?',
    'graph_support': 'case_id=?',
    'graph_member': 'case_id=?',
    'methodology_progress': 'case_id=?',
    'report': 'case_id=?',
    'report_file': 'case_id=?',
}
FILES = ('execution_input', 'attachment', 'report_file')
IDS = ('cases', 'execution_input', 'execution', 'evidence', 'observation', 'attachment', 'report', 'report_file')
INTEGER_IDS = {'evidence_change', 'evidence_validation'}
HEX_ID = re.compile(r'[0-9a-f]{32}')
HASH = re.compile(r'[0-9a-f]{64}')
GRAPH_ID = re.compile(r'(?:[emg]-[0-9a-f]{32}|[an]-[0-9a-f]{64})')
SCOPES = {'people', 'companies'}
STATES = {'pending', 'validated', 'discarded'}
RASTER = {'image/png', 'image/jpeg', 'image/gif', 'image/webp'}
MEDIA = RASTER | {'application/pdf', 'application/octet-stream', 'image/tiff'}
MAX_FILE = 32 * 1024 * 1024
MAX_ROWS = 100_000


class InvalidArchive(ValueError):
    pass


def need(ok, message='Los datos o referencias del paquete no son válidos.'):
    if not ok:
        raise InvalidArchive(message)


def decode_json(data):
    def pairs(fields):
        result = dict(fields)
        need(len(result) == len(fields), 'El JSON contiene claves repetidas.')
        return result

    def no_constant(_):
        raise InvalidArchive('El JSON contiene un número no válido.')

    return json.loads(data, object_pairs_hook=pairs, parse_constant=no_constant)


def encode_json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'), sort_keys=True).encode()


def get_records(conn, case_id):
    return {table: [dict(row) for row in conn.execute(f'SELECT * FROM {table} WHERE {where} ORDER BY rowid', (case_id,))]
            for table, where in CASE_TABLES.items()}


def file_records(records):
    return (row for table in FILES for row in records[table])


def all_files(conn):
    for table in FILES:
        for row in conn.execute(f'SELECT id, name, size, sha256, media_type FROM {table}'):
            yield dict(row)


def columns(conn):
    return {table: tuple(conn.execute(f'PRAGMA table_info({table})')) for table in CASE_TABLES}


def check_rows(records, expected):
    need(type(records) is dict and records.keys() == CASE_TABLES.keys(), 'El expediente no tiene el esquema esperado.')
    need(all(type(rows) is list for rows in records.values()))
    need(sum(map(len, records.values())) <= MAX_ROWS, 'El expediente supera el límite de registros.')
    for table, rows in records.items():
        metadata = expected[table]
        fields = {column['name'] for column in metadata}
        for row in rows:
            need(type(row) is dict and row.keys() == fields)
            for column in metadata:
                value = row[column['name']]
                if value is None:
                    need(not (column['notnull'] or column['pk']))
                elif column['type'] == 'TEXT':
                    need(type(value) is str and '\x00' not in value)
                elif column['type'] == 'INTEGER':
                    need(type(value) is int and -(2**63) <= value < 2**63)
                elif column['type'] == 'REAL':
                    need(type(value) in (float, int) and math.isfinite(value))
                else:
                    raise InvalidArchive('Tipo de dato no admitido.')


def insert_records(conn, records, *, fresh_integer_ids=False):
    for table in CASE_TABLES:
        rows = records[table]
        if not rows:
            continue
        keys = tuple(key for key in rows[0] if not (fresh_integer_ids and table in INTEGER_IDS and key == 'id'))
        sql = f"INSERT INTO {table} ({','.join(keys)}) VALUES ({','.join('?' for _ in keys)})"
        conn.executemany(sql, (tuple(row[key] for key in keys) for row in rows))


def _index(rows, key='id'):
    result = {row[key]: row for row in rows}
    need(len(result) == len(rows), 'El expediente contiene identificadores repetidos.')
    return result


def _hex(value):
    need(isinstance(value, str) and HEX_ID.fullmatch(value), 'Identificador interno no válido.')
    return value


def _safe_url(value):
    if value is not None:
        try:
            canonical_url(value)
        except HTTPException as exc:
            raise InvalidArchive('El expediente contiene una URL no válida.') from exc


def _graph_id(value):
    need(isinstance(value, str) and GRAPH_ID.fullmatch(value), 'Identificador de grafo no válido.')
    return value


def _file(row, table):
    size_limit = MAX_FILE if table == 'execution_input' else MAX_FILE // 2
    need(type(row['size']) is int and 0 < row['size'] <= size_limit)
    need(HASH.fullmatch(row['sha256']) and row['media_type'] in MEDIA)
    name = row['name']
    need(0 < len(name) <= 160 and name.isprintable() and '/' not in name and '\\' not in name and name not in {'.', '..'})
    if table == 'report_file':
        need(row['media_type'] in RASTER if row['kind'] == 'image' else row['media_type'] == 'application/pdf')
    elif table == 'execution_input':
        need(row['media_type'] != 'application/octet-stream')
    else:
        need(row['media_type'] != 'image/tiff')


def _report(row, attachments, report_files, historical):
    selection = decode_json(row['selection'])
    reports.Selection.model_validate(selection, strict=True)
    sections = decode_json(row['sections'])
    need(isinstance(sections, dict) and set(sections) <= {'summary', 'scope', 'evidence', 'validation', 'conclusions'}
         and all(type(value) is str and len(value) <= 32_000 for value in sections.values()))
    snapshot = decode_json(row['snapshot'])
    need(isinstance(snapshot, dict) and set(snapshot) == {'context', 'evidence', 'evidence_at', 'citations'})
    need(isinstance(snapshot['context'], dict) and set(snapshot['context']) == {'case_name'}
         and type(snapshot['context']['case_name']) is str and type(snapshot['evidence_at']) is str)
    need(isinstance(snapshot['evidence'], list) and isinstance(snapshot['citations'], list))
    need(set(selection) == {'evidence_ids', 'omit_fields', 'include_attachments'})
    for item in snapshot['evidence']:
        need(isinstance(item, dict) and {'id', 'revision', 'state', 'images'} <= item.keys())
    items = _index(snapshot['evidence'])
    need(list(items) == selection['evidence_ids'])
    for key in [*items, *selection['omit_fields']]:
        historical('evidence', key, row['scope'])
    for key in selection['include_attachments']:
        historical('attachment', key, row['scope'])
    images = set()
    citations = set()
    for citation in snapshot['citations']:
        need(isinstance(citation, dict) and set(citation) == {
            'tool_id', 'tool_name', 'tool_version', 'counted_at', 'active_evidence', 'validated_evidence',
        })
        need(all(citation[key] is None or type(citation[key]) is str for key in ('tool_name', 'tool_version')))
        need(type(citation['tool_id']) is str and type(citation['counted_at']) is str and citation['tool_id'] not in citations)
        need(type(citation['active_evidence']) is int and type(citation['validated_evidence']) is int
             and 0 <= citation['validated_evidence'] <= citation['active_evidence'] <= len(items))
        citations.add(citation['tool_id'])
    for item in items.values():
        need(item['state'] in STATES and type(item['revision']) is int and item['revision'] > 0)
        need(isinstance(item['images'], list))
        need(set(item) <= {'id', 'revision', 'state', 'images', 'title', 'description', 'url', 'sources', 'tools',
                           'acquired_at', 'confidence', 'validation_method', 'validated_at'})
        for key in ('title', 'description', 'url', 'acquired_at', 'validation_method', 'validated_at'):
            need(item.get(key) is None or type(item[key]) is str)
        _safe_url(item.get('url'))
        confidence = item.get('confidence')
        need(confidence is None or type(confidence) is int and 0 <= confidence <= 100)
        need(isinstance(item.get('sources', []), list) and all(type(source) is str for source in item.get('sources', [])))
        need(isinstance(item.get('tools', []), list))
        for tool in item.get('tools', []):
            need(isinstance(tool, dict) and set(tool) == {'tool_id', 'tool_name', 'tool_version'}
                 and type(tool['tool_id']) is str
                 and all(tool[key] is None or type(tool[key]) is str for key in ('tool_name', 'tool_version')))
        for image in item['images']:
            need(isinstance(image, dict) and set(image) == {'attachment_id', 'file_id', 'name', 'size', 'sha256', 'media_type'})
            aid, fid = _hex(image['attachment_id']), _hex(image['file_id'])
            need(aid in selection['include_attachments'] and fid in report_files and fid not in images)
            original = report_files[fid]
            need(original['report_id'] == row['id'] and original['kind'] == 'image'
                 and all(original[key] == image[key] for key in ('name', 'size', 'sha256', 'media_type')))
            need(aid not in attachments or attachments[aid]['sha256'] == original['sha256'])
            images.add(fid)
    return images


def check_case(records, conn, *, active_allowed=False):
    need(len(records['cases']) == 1, 'El archivo debe contener un solo expediente.')
    case = records['cases'][0]
    case_id = _hex(case['id'])
    NewCase.model_validate({key: case[key] for key in ('name', 'scope', 'description')}, strict=True)
    EditCase.model_validate({'notes': case['notes']}, strict=True)
    for rows in records.values():
        for row in rows:
            need(row.get('case_id', case_id) == case_id and row.get('scope', 'people') in SCOPES)
    indexes = {table: _index(records[table]) for table in IDS}
    claimed = set()
    for rows in indexes.values():
        for identifier in rows:
            need(_hex(identifier) not in claimed, 'El expediente contiene identificadores repetidos.')
            claimed.add(identifier)
    evidence = indexes['evidence']
    observations = indexes['observation']
    attachments = indexes['attachment']
    runs = indexes['execution']
    events = {(row['scope'], row['event_id']): row['observation_id'] for row in records['evidence_event']}
    graph_rows = _index(records['graph_element'])
    files = indexes['report_file']

    def history(table, identifier, scope=None):
        # Deleted or regrouped evidence and old report attachments are historical IDs.
        _hex(identifier)
        if table == 'attachment':
            found = conn.execute('SELECT case_id,scope FROM attachment JOIN evidence ON evidence.id=attachment.evidence_id '
                                 'WHERE attachment.id=?', (identifier,)).fetchone()
        else:
            found = conn.execute('SELECT case_id,scope FROM evidence WHERE id=?', (identifier,)).fetchone()
        need(not found or (found['case_id'] == case_id and (scope is None or found['scope'] == scope)),
             'El paquete contiene una referencia a otro expediente o ámbito.')

    def endpoint(identifier, scope):
        _graph_id(identifier)
        if identifier.startswith('e-'):
            history('evidence', identifier[2:], scope)
        elif identifier.startswith('m-'):
            need(identifier in graph_rows and graph_rows[identifier]['scope'] == scope
                 and graph_rows[identifier]['category'] == 'node')
        else:
            # A projected node can have disappeared; its correction remains reviewable.
            need(identifier.startswith('n-'))

    for table in FILES:
        for row in records[table]:
            _file(row, table)
    for row in records['execution']:
        need(HASH.fullmatch(row['request_hash']) and _hex(row['request_id']))
        params = decode_json(row['params'])
        need(isinstance(params, dict) and set(params) == {'context'}
             and (params['context'] is None or isinstance(params['context'], str)))
        need(active_allowed or row['state'] not in {'pending', 'running'}, 'El paquete contiene ejecuciones activas.')
        need((row['kind'] in {'image', 'file'}) == (row['input_file'] is not None))
        if row['input_file'] is not None:
            need(row['input_file'] in indexes['execution_input'] and row['input'] == row['input_file'])
    for row in evidence.values():
        _safe_url(row['url'])
        _safe_url(row['canonical_url'])
        need(row['revision'] > 0)
    for row in observations.values():
        item = evidence[row['evidence_id']]
        need(events.get((item['scope'], row['event_id'])) == row['id'])
        for field in ('url', 'canonical_url', 'graph_url'):
            _safe_url(row[field])
        for field in ('data', 'original'):
            value = decode_json(row[field])
            need(safe_observation(value, mapping=field == 'data') == value)
        need(isinstance(decode_json(row['assertion']), dict))
        if row['execution_id'] is not None:
            need(row['execution_id'] in runs and runs[row['execution_id']]['scope'] == item['scope'])
    for (scope, event), identifier in events.items():
        need(0 < len(event) <= 300)
        if identifier is not None:
            obs = observations[identifier]
            need(obs['event_id'] == event and evidence[obs['evidence_id']]['scope'] == scope)
    for row in attachments.values():
        if row['observation_id'] is not None:
            need(observations[row['observation_id']]['evidence_id'] == row['evidence_id'])
    for row in records['evidence_validation']:
        history('evidence', row['origin_id'], evidence[row['evidence_id']]['scope'])
        need(row['previous_state'] in STATES and row['state'] in STATES)
    for row in records['evidence_change']:
        history('evidence', row['evidence_id'])
        if row['related_id'] is not None:
            history('evidence', row['related_id'], evidence.get(row['evidence_id'], {}).get('scope'))
    for identifier, row in graph_rows.items():
        _graph_id(identifier)
        category = row['category']
        need(identifier[0] in {'auto': 'ean', 'edge': 'm', 'node': 'm', 'group': 'g'}[category])
        need(row['hidden'] in (0, 1) and row['review'] in (0, 1))
        need((row['x'] is None) == (row['y'] is None) and all(abs(row[key]) <= 1_000_000 for key in ('x', 'y') if row[key] is not None))
        if category == 'edge':
            need(row['source_id'] != row['target_id'])
            endpoint(row['source_id'], row['scope'])
            endpoint(row['target_id'], row['scope'])
        else:
            need(row['source_id'] is None and row['target_id'] is None)
            if identifier.startswith('e-'):
                history('evidence', identifier[2:], row['scope'])
    for row in records['graph_support']:
        element = graph_rows[row['element_id']]
        need(element['scope'] == evidence[row['evidence_id']]['scope'] and element['category'] in {'edge', 'node'})
    for row in records['graph_member']:
        group = graph_rows[row['group_id']]
        need(group['category'] == 'group')
        endpoint(row['member_id'], group['scope'])
    for row in records['methodology_progress']:
        need(all(0 < len(row[key]) <= 180 for key in ('route_id', 'step_id')))
    image_ids = set()
    for row in records['report']:
        image_ids.update(_report(row, attachments, files, history))
    for row in files.values():
        need(row['report_id'] in indexes['report'] and (row['kind'] != 'image' or row['id'] in image_ids))
    return case


def copy_records(records, conn):
    case_id = records['cases'][0]['id']
    ids = {row['id']: new_id() for table in IDS for row in records[table]}
    evidence_history = set()
    attachment_history = set()
    for row in records['evidence_validation']:
        evidence_history.add(row['origin_id'])
    for row in records['evidence_change']:
        evidence_history.add(row['evidence_id'])
        if row['related_id'] is not None:
            evidence_history.add(row['related_id'])
    for row in records['report']:
        selected = decode_json(row['selection'])
        evidence_history.update(selected['evidence_ids'])
        evidence_history.update(selected['omit_fields'])
        attachment_history.update(selected['include_attachments'])
    for identifier in evidence_history | attachment_history:
        if identifier not in ids:
            ids[identifier] = new_id()
    graph_ids = graph.projection_id_map(conn, case_id, ids)

    def graph_id(identifier):
        if identifier is None:
            return None
        if identifier not in graph_ids:
            if identifier[0] == 'e':
                if identifier[2:] not in ids:
                    ids[identifier[2:]] = new_id()
                new = 'e-' + ids[identifier[2:]]
            elif identifier[0] in 'mg':
                new = identifier[:2] + new_id()
            else:
                new = identifier[:2] + hashlib.sha256((ids[case_id] + identifier).encode()).hexdigest()
            graph_ids[identifier] = new
        return graph_ids[identifier]

    events = {}
    for row in records['evidence_event']:
        key = (row['scope'], row['event_id'])
        events[key] = ids[row['event_id']] if row['event_id'] in ids else new_id()
    requests = {row['request_id'] for row in records['execution']}
    requests = {key: new_id() for key in requests}
    scope_by_evidence = {row['id']: row['scope'] for row in records['evidence']}
    result = {table: [] for table in records}
    for table, rows in records.items():
        for source in rows:
            if table == 'report':
                result[table].append(reports.remap_report(source, ids))
                continue
            row = dict(source)
            if table in IDS:
                row['id'] = ids[row['id']]
            if 'case_id' in row:
                row['case_id'] = ids[case_id]
            for key in ('evidence_id', 'observation_id', 'related_id', 'origin_id', 'execution_id', 'report_id'):
                if row.get(key) is not None:
                    row[key] = ids[row[key]]
            if table.startswith('graph_'):
                for key in ('id', 'source_id', 'target_id', 'element_id', 'group_id', 'member_id'):
                    if key in row:
                        row[key] = graph_id(row[key])
            if table == 'execution':
                row['request_id'] = requests[row['request_id']]
                if row['input_file'] is not None:
                    row['input'] = row['input_file'] = ids[row['input_file']]
            if table in {'observation', 'evidence_event'}:
                scope = source['scope'] if table == 'evidence_event' else scope_by_evidence[source['evidence_id']]
                row['event_id'] = events[scope, row['event_id']]
            result[table].append(row)
    return result, ids


def expected_schema(conn):
    return tuple(tuple(row) for row in conn.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"
    ))


def validate_snapshot(conn, schema, expected):
    need(expected_schema(conn) == schema, 'La copia de SQLite no tiene el esquema esperado.')
    need(conn.execute('PRAGMA integrity_check(1)').fetchone()[0] == 'ok', 'La integridad de SQLite no es válida.')
    need(conn.execute('PRAGMA foreign_key_check').fetchone() is None, 'El respaldo contiene referencias rotas.')
    need(not conn.execute("SELECT 1 FROM operation_settings WHERE key<>'active_case' OR value NOT IN (SELECT id FROM cases)").fetchone(),
         'Los ajustes locales de la copia no son válidos.')
    used_files = set()
    for (case_id,) in conn.execute('SELECT id FROM cases'):
        records = get_records(conn, case_id)
        check_rows(records, expected)
        check_case(records, conn)
        for row in file_records(records):
            need(row['id'] not in used_files, 'El respaldo tiene originales con identificadores repetidos.')
            used_files.add(row['id'])
    return used_files
