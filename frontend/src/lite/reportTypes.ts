export const sections = [
  ["summary", "Resumen ejecutivo"],
  ["scope", "Alcance"],
  ["evidence", "Evidencias y fuentes"],
  ["validation", "Validación y metodología"],
  ["conclusions", "Conclusiones y limitaciones"],
] as const;

export const fields = [
  ["title", "título"], ["description", "descripción"], ["url", "URL"], ["source", "fuentes"],
  ["tools", "herramientas"], ["date", "fechas"], ["validation", "método de validación"], ["confidence", "confianza"],
] as const;

export const stateLabels = {pending: "Pendiente", validated: "Validada", discarded: "Descartada · no válida"} as const;
export const staleLabels = {
  changed: "fuente modificada", missing: "fuente eliminada", merged: "fuente agrupada", split: "fuente separada",
} as const;

export type Section = typeof sections[number][0];
export type Field = typeof fields[number][0];
export type Selection = {
  evidence_ids: string[];
  omit_fields: Record<string, Field[]>;
  include_attachments: string[];
};
export type EvidenceOption = {
  id: string;
  title: string;
  state: keyof typeof stateLabels;
  attachments: { id: string; name: string }[];
};
export type LinkStatus = { id: string; status: keyof typeof staleLabels; related_id?: string };
export type ToolCounts = {
  tool_id: string;
  tool_name: string | null;
  active_evidence: number;
  validated_evidence: number;
};
export type CaseToolCounts = ToolCounts & { reports: number; executions: number };
export type ReportListItem = { id: string; title: string; updated_at: string };
export type Report = ReportListItem & {
  sections: Partial<Record<Section, string>>;
  selection: Selection;
  options: EvidenceOption[];
  stale: LinkStatus[];
  tools: ToolCounts[];
  pdfs: { id: string; name: string; size: number; created_at: string }[];
};
export type Regeneration = { block: "scope" | "evidence"; selection?: Selection };
export type Impact = {
  html: string;
  token: string;
  impact: { added: number; removed: number; changed: number; scope_changed: boolean };
};

export function setItem<T>(items: readonly T[], item: T, active: boolean): T[] {
  return active ? [...new Set([...items, item])] : items.filter((value) => value !== item);
}
