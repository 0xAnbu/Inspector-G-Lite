"""Read models for the scoped investigation workspace."""

import json
from unicodedata import normalize

from fastapi import APIRouter, HTTPException

from .db import Database, Scope, require_case
from .inputs import TYPES
from .knowledge import Knowledge
from .knowledge_documents import InputType


def _name(value: str) -> str:
    return ''.join(char for char in normalize('NFD', value.casefold()) if not '\u0300' <= char <= '\u036f')


def router(db: Database, knowledge: Knowledge) -> APIRouter:
    api = APIRouter(prefix='/api')

    @api.get('/cases/{case_id}/investigation')
    def dashboard(case_id: str, scope: Scope):
        with db.transaction() as conn:
            require_case(conn, case_id)
            groups = [dict(row) for row in conn.execute('''
                SELECT e.id, e.title, e.state, count(o.id) AS observation_count,
                       count(DISTINCT coalesce(o.tool_id, o.tool_name)) AS tool_count,
                       json_group_array(DISTINCT o.tool_name) FILTER (WHERE o.tool_name IS NOT NULL) AS names
                FROM evidence e LEFT JOIN observation o ON o.evidence_id=e.id
                WHERE e.case_id=? AND e.scope=? AND e.state IN ('pending', 'validated')
                GROUP BY e.id ORDER BY e.acquired_at DESC, e.id
            ''', (case_id, scope))]
            recent = [dict(row) for row in conn.execute('''
                SELECT id, title, description, kind, state, acquired_at FROM evidence
                WHERE case_id=? AND scope=? AND state IN ('pending', 'validated')
                ORDER BY acquired_at DESC, id LIMIT 3
            ''', (case_id, scope))]
        for group in groups:
            group['tool_names'] = sorted(json.loads(group.pop('names')), key=lambda name: (_name(name), name))
        validated = sum(group['state'] == 'validated' for group in groups)
        return {
            'counts': {'active': len(groups), 'observations': sum(group['observation_count'] for group in groups),
                       'validated': validated, 'pending': len(groups) - validated},
            'groups': groups,
            'recent': recent,
        }

    @api.get('/investigation/recommendations')
    def recommendations(scope: Scope, kind: InputType, category: str | None = None):
        if scope not in TYPES[kind][1]:
            raise HTTPException(422, 'El tipo de dato no corresponde al ámbito seleccionado.')
        catalog = knowledge.catalog()
        entries = []
        adapters = set()
        compatible_categories = set()
        for entry in catalog.entries:
            if entry.scope != scope or entry.hidden or entry.status == 'broken':
                continue
            if entry.integration == 'internal':
                if entry.adapter_id is not None:
                    adapters.add(entry.adapter_id)
            elif kind in entry.input_types:
                compatible_categories.add(entry.category_id)
                if category is None or entry.category_id == category:
                    entries.append(entry)
        entries.sort(key=lambda row: (not row.favorite, row.status != 'working', row.cost != 'free',
                                      _name(row.name), row.id))
        categories = sorted((row for row in catalog.categories if row.id in compatible_categories),
                            key=lambda row: (_name(row.name), row.id))
        return {'adapters': sorted(adapters), 'categories': categories, 'entries': [
            {'id': row.id, 'name': row.name, 'category_id': row.category_id, 'description': row.description,
             'favorite': row.favorite, 'status': row.status, 'cost': row.cost,
             'url': row.url, 'template': row.template if row.template and row.template.input_type == kind else None}
            for row in entries
        ]}

    return api
