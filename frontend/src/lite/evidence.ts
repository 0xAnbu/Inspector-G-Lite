import type { Scope } from "./api";

export const states = { pending: "Pendiente", validated: "Validada", discarded: "Descartada" } as const;
export type EvidenceState = keyof typeof states;
export const methods = { manual: "Manual", contraste: "Contraste de fuentes", documental: "Documental", tecnico: "Técnico", otro: "Otro" } as const;
export const kinds = {
  evidence: "Evidencia", note: "Nota", resource: "Recurso", profile: "Perfil", url: "URL", alias: "Alias",
  person: "Persona", company: "Empresa", email: "Correo", phone: "Teléfono", domain: "Dominio", ip: "IP",
  location: "Ubicación", document: "Documento", image: "Imagen", metadata: "Metadatos", other: "Otro",
  account: "Cuenta", exposure: "Exposición", mention: "Mención web", dns: "DNS",
} as const;
export const graphKinds = ["evidence", "resource", "profile", "url", "alias", "person", "company", "email", "phone", "domain", "ip", "location", "document"] as const;
export const kindName = (kind: string) => kind === "group" ? "Grupo" : kinds[kind as keyof typeof kinds] ?? kind;
export const stateClass = (state: EvidenceState) => state === "validated" ? "ok" : state === "discarded" ? "discarded" : "warn";
export const stamp = (value: string | null) => value ? new Date(value).toLocaleString("es-ES") : "Desconocida";
export const isRaster = (mediaType: string) => Object.hasOwn({"image/png": true, "image/jpeg": true, "image/gif": true, "image/webp": true}, mediaType);
export const describe = (error: unknown) => error instanceof Error ? error.message : String(error);

export interface EvidenceRow {
  id: string;
  scope: Scope;
  kind: string;
  title: string;
  description: string;
  url: string | null;
  source: string | null;
  tool_id: string | null;
  tool_name: string | null;
  tool_version: string | null;
  state: EvidenceState;
  confidence: number | null;
  acquired_at: string;
  updated_at: string;
  validation_method: keyof typeof methods | null;
  validated_at: string | null;
  notice: string | null;
  revision: number;
  tool_names: string[];
  tool_count: number;
  observation_count: number;
  source_count: number;
}

export interface Attachment {
  id: string;
  observation_id: string | null;
  name: string;
  size: number;
  sha256: string;
  media_type: string;
  created_at: string;
}

export interface Observation {
  id: string;
  title: string;
  description: string;
  kind: string;
  url: string | null;
  tool_name: string | null;
  tool_id: string | null;
  tool_version: string | null;
  execution_id: string | null;
  source: string | null;
  observed_at: string;
  data: Record<string, unknown>;
  original: unknown;
}

export interface EvidenceDetail extends EvidenceRow {
  observations: Observation[];
  attachments: Attachment[];
  suggestions: Pick<EvidenceRow, "id" | "title" | "kind" | "state">[];
  validation_history: {origin_id: string; previous_state: EvidenceState; state: EvidenceState; method: keyof typeof methods | null; created_at: string}[];
}

export function evidencePath(caseId: string, scope: Scope, suffix = "", filters: Record<string, string> = {}) {
  return `/api/cases/${encodeURIComponent(caseId)}/evidence${suffix}?${new URLSearchParams({scope, ...filters})}`;
}

export function hashHref(params: URLSearchParams, patch: Record<string, string | undefined>) {
  const next = new URLSearchParams(params);
  for (const [key, value] of Object.entries(patch)) {
    if (value) next.set(key, value);
    else next.delete(key);
  }
  return `#/evidencias${next.size ? "?" + next : ""}`;
}
