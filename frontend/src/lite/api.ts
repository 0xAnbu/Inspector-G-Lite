export type Scope = "people" | "companies";
export type Case = {
  id: string;
  scope: Scope;
  name: string;
  description: string;
  notes: string;
  created_at: string;
  updated_at: string;
};

export function json(value: unknown, method = "POST"): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(value) };
}

export async function fetchLocal(path: string, init?: RequestInit): Promise<Response> {
  if (!path.startsWith("/api/")) throw new Error("Ruta local no válida.");
  const headers = new Headers(init?.headers);
  headers.set("X-Inspector-G", "1");
  const response = await fetch(path, { ...init, headers, mode: "same-origin", cache: "no-store" });
  if (!response.ok) {
    const info = await response.json().catch(() => null);
    const detail = info?.detail;
    throw new Error(typeof detail === "string" ? detail : detail?.message ??
      `No se pudo completar la operación (${response.status}).`);
  }
  return response;
}

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetchLocal(path, init);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

export function routeParams(): URLSearchParams {
  return new URLSearchParams(location.hash.split("?", 2)[1] ?? "");
}
