import type { Scope } from "./api";

export const knowledgeApi = "/api/knowledge";
export const scopeNames: Record<Scope, string> = { people: "Personas", companies: "Empresas" };
export const types = {
  alias: "Alias", name: "Nombre", email: "Correo", phone: "Teléfono", domain: "Dominio",
  file: "Archivo", image: "Imagen", company_name: "Razón social", ip: "IP", company_registry: "Registro mercantil",
  url: "URL", location: "Ubicación",
} as const;
export type InputType = keyof typeof types;
// Tool categories: data types plus "Utilidades", which groups tools but is never investigated.
export const toolTypes = { ...types, utility: "Utilidades" } as const;
export type ToolType = keyof typeof toolTypes;
export const costs = { free: "Gratis", freemium: "Freemium", paid: "De pago" } as const;
export const statuses = { working: "Funciona", broken: "No funciona" } as const;
export const geographies = { global: "Global", spain: "España", us_only: "Solo EE. UU.", restricted: "Otra restricción" } as const;
export const integrations = { internal: "Interna", external: "Externa" } as const;
export type Cost = keyof typeof costs;
export type Status = keyof typeof statuses;
export type Geography = keyof typeof geographies;
export type Integration = keyof typeof integrations;
export type Template = { input_type: InputType; url: string };
export type ToolFields = {
  name: string; aliases: string[]; description: string; url: string | null; url_note: string;
  favorite: boolean; hidden: boolean; status: Status | null; cost: Cost | null; geography: Geography | null;
  spain_available: boolean | null; account_required: boolean | null; api_key_required: boolean | null;
  subscription_required: boolean | null; integration: Integration; adapter_id: string | null;
  input_types: ToolType[]; instructions: string; template: Template | null; verified_on: string | null;
  verification_kind: "own" | "documented" | null; verification_note: string; notes: string;
};
export type Entry = ToolFields & { id: string; scope: Scope };
export type Catalog = { schema_version: 1; entries: Entry[] };
export type ToolReference = { id: string; name: string; mention?: string | null };
export type Step = { id?: string; title: string; objective: string; actions: string; tools: ToolReference[]; expected: string; next: string };
export type Route = { id: string; scope: Scope; title: string; input_types: InputType[]; guidance: string | null; steps: Step[] };
export type Method = { schema_version: 1; guidance: Record<Scope, string | null>; routes: Route[] };
export type Snapshot<T> = { revision: string | null; data: T | null; error: string | null };
export type Progress = { routes: { id: string; title: string; total: number; completed: string[] }[] };
export type Statistics = {
  cutoff: string | null;
  tools: { scope: Scope; tool_id: string; tool_name: string; tool_version: string | null;
    active_evidence: number; validated_evidence: number; reports: number; executions: number }[];
};
export const adapters = ["sherlock", "maigret", "spiderfoot", "exiftool", "phonenumbers", "holehe", "ghunt", "h8mail", "phoneinfoga", "ignorant", "maltego", "whatsmyname", "leaks", "websearch"];

export function blankTool(): ToolFields {
  return { name: "", aliases: [], description: "", url: null, url_note: "", favorite: false, hidden: false,
    status: null, cost: null, geography: null, spain_available: null, account_required: null, api_key_required: null,
    subscription_required: null, integration: "external", adapter_id: null, input_types: [], instructions: "",
    template: null, verified_on: null, verification_kind: null, verification_note: "", notes: "" };
}

export function toolFields(entry: Entry): ToolFields {
  const { id: _id, scope: _scope, ...fields } = entry;
  return fields;
}

export const yesNo = (value: boolean | null) => value === null ? "-" : value ? "Sí" : "No";
export const errorText = (error: unknown) => error instanceof Error ? error.message : "No se pudo completar la operación.";
export const param = (hash: string, key: string) => new URLSearchParams(hash.split("?")[1] ?? "").get(key);
export const withParam = (path: string, name: string, value: string) => `${path}?${new URLSearchParams({ [name]: value })}`;
export const fold = (text: string) => text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLocaleLowerCase("es");

export function templateDestination(template: Template, input: string): string {
  const value = input.trim();
  if (!value || value.length > 2000 || /[\x00-\x1f\x7f]/.test(value)) return "";
  const token = `{${template.input_type}}`;
  try {
    const origin = new URL(template.url).origin;
    const raw = template.url.replace(token, encodeURIComponent(value));
    const dest = new URL(raw);
    if (dest.origin !== origin || !["http:", "https:"].includes(dest.protocol) || dest.username || dest.password) return "";
    if (value === "." || value === "..") return "";
    return raw;
  } catch {
    return "";
  }
}

export function downloadJson(name: string, data: unknown) {
  const href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + "\n"], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = href;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}
