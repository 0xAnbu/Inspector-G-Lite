"""Tool statistics derived from observations, reports and internal execution history."""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StrictBool

from .db import Database, Scope, now, require_case

SCHEMA = """
CREATE TABLE IF NOT EXISTS statistics_cutoff (
    id INTEGER PRIMARY KEY CHECK (id=1),
    cutoff TEXT NOT NULL
);
"""

# A source contributes its historical name/version but only its stable ID participates in counting.
# Operational evidence uses the association timestamp, not the evidence's creation or edit timestamp.
QUERY = """
WITH events(scope, tool_id, tool_name, tool_version, at, source, ref, validated) AS (
    SELECT e.scope, o.tool_id, o.tool_name, o.tool_version, o.observed_at, 'evidence', e.id, e.state='validated'
    FROM observation o JOIN evidence e ON e.id=o.evidence_id
    WHERE o.tool_id IS NOT NULL AND o.tool_id<>'' AND e.state IN ('pending','validated')
      AND (:case_id IS NULL OR e.case_id=:case_id) AND (:scope IS NULL OR e.scope=:scope)
      AND (:cutoff IS NULL OR o.observed_at>:cutoff)
    UNION ALL
    SELECT r.scope, j.value->>'tool_id', j.value->>'tool_name', j.value->>'tool_version',
           j.value->>'counted_at', 'report', r.id, 0
    FROM report r, json_each(r.snapshot, '$.citations') j
    WHERE (:case_id IS NULL OR r.case_id=:case_id) AND (:scope IS NULL OR r.scope=:scope)
      AND (:cutoff IS NULL OR (j.value->>'counted_at')>:cutoff)
    UNION ALL
    SELECT x.scope, x.tool_id, x.tool_name, x.tool_version, x.started_at, 'execution', x.id, 0
    FROM execution x
    WHERE x.started_at IS NOT NULL AND x.tool_id IS NOT NULL AND x.tool_id<>''
      AND (:case_id IS NULL OR x.case_id=:case_id) AND (:scope IS NULL OR x.scope=:scope)
      AND (:cutoff IS NULL OR x.started_at>:cutoff)
), latest AS (
    SELECT scope,tool_id,tool_name,tool_version,
           row_number() OVER (PARTITION BY scope,tool_id ORDER BY
               (coalesce(tool_name,'')<>'') DESC, at DESC, (coalesce(tool_version,'')<>'') DESC, source, ref,
               tool_name, tool_version) AS priority
    FROM events
), counts AS (
    SELECT scope, tool_id,
           count(DISTINCT CASE WHEN source='evidence' THEN ref END) AS active_evidence,
           count(DISTINCT CASE WHEN source='evidence' AND validated THEN ref END) AS validated_evidence,
           count(DISTINCT CASE WHEN source='report' THEN ref END) AS reports,
           count(DISTINCT CASE WHEN source='execution' THEN ref END) AS executions
    FROM events GROUP BY scope,tool_id
)
SELECT c.*, l.tool_name, l.tool_version FROM counts c JOIN latest l USING(scope,tool_id)
WHERE l.priority=1
"""


class ResetStatistics(BaseModel):
    confirm: StrictBool


def router(db: Database) -> APIRouter:
    api = APIRouter(prefix="/api/statistics")

    @api.get("")
    def statistics(case_id: str | None = None, scope: Scope | None = None):
        with db.transaction() as conn:
            cutoff = None
            if case_id is not None:
                require_case(conn, case_id)
            else:
                row = conn.execute("SELECT cutoff FROM statistics_cutoff WHERE id=1").fetchone()
                if row is not None:
                    cutoff = row["cutoff"]
            tools = [dict(row) for row in conn.execute(QUERY, {"case_id": case_id, "scope": scope, "cutoff": cutoff})]
        tools.sort(key=lambda tool: (-tool["validated_evidence"], -tool["active_evidence"],
                                     (tool["tool_name"] or tool["tool_id"]).casefold(), tool["tool_id"], tool["scope"]))
        return {"cutoff": cutoff, "tools": tools}

    @api.post("/reset")
    def reset(body: ResetStatistics):
        if not body.confirm:
            raise HTTPException(409, "Confirme el reinicio de estadísticas globales")
        with db.transaction() as conn:
            cutoff = now()
            conn.execute("INSERT INTO statistics_cutoff(id,cutoff) VALUES (1,?) "
                         "ON CONFLICT(id) DO UPDATE SET cutoff=excluded.cutoff", (cutoff,))
        return {"cutoff": cutoff}

    return api
