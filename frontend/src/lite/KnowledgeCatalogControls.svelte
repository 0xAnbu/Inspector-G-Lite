<script lang="ts">
  import { json, request, type Scope } from "./api";
  import Modal from "../components/ui/Modal.svelte";
  import { downloadJson, errorText, knowledgeApi, scopeNames, type Catalog, type Snapshot } from "./knowledge";

  type Summary = { revision: string | null; error: string | null; scopes: Partial<Record<Scope, {
    total: number; active: number; hidden: number; explicitly_hidden: number; working: number; broken: number; unknown: number;
  }>> };
  type Change = { id: string; key: string; name: string; scope: Scope; previous_scope: Scope | null;
    kind: "category" | "entry"; change: "add" | "update" | "delete" | "scope_conflict"; values: Record<string, [unknown, unknown]> };
  type Preview = { revision: string; preview: string; changes: Change[] };
  const labels = { add: "Alta", update: "Cambio", delete: "Eliminación", scope_conflict: "Conflicto de ámbito" };
  const fields: Record<string, string> = {
    scope: "ámbito", name: "nombre", category_id: "categoría", aliases: "alias", description: "descripción", url: "URL oficial",
    url_note: "motivo de ausencia de enlace", favorite: "favorita", hidden: "oculta", status: "estado", cost: "coste",
    geography: "geografía", spain_available: "disponibilidad desde España", account_required: "cuenta", api_key_required: "clave API",
    subscription_required: "suscripción", integration: "integración", adapter_id: "adaptador", input_types: "datos compatibles",
    instructions: "instrucciones", template: "plantilla", verified_on: "fecha de verificación", verification_kind: "tipo de verificación",
    verification_note: "nota de verificación", notes: "notas",
  };
  const display = (value: unknown) => value === null || value === "" ? "-" : typeof value === "boolean" ? value ? "Sí" : "No"
    : typeof value === "string" ? value : JSON.stringify(value);
  let snapshot = $state<Snapshot<Catalog>>({ revision: null, data: null, error: null });
  let summary = $state<Summary | null>(null);
  let problem = $state("");
  let message = $state("");
  let busy = $state(false);
  let open = $state(false);
  let text = $state("");
  let preview = $state<Preview | null>(null);
  let decisions = $state<Record<string, string>>({});
  let affected = $derived(preview?.changes.filter(row => decisions[row.key] === "apply" || decisions[row.key] === "replace_scope").length ?? 0);
  let complete = $derived(preview?.changes.every(row => !!decisions[row.key]) ?? false);

  $effect(() => { void reload(); });

  async function reload() {
    problem = "";
    try {
      [snapshot, summary] = await Promise.all([
        request<Snapshot<Catalog>>(`${knowledgeApi}/catalog`), request<Summary>(`${knowledgeApi}/catalog/summary`),
      ]);
    } catch (error) { problem = errorText(error); }
  }

  async function readImport(file?: File) {
    if (!file) return;
    if (file.size > 8 * 1024 * 1024) { problem = "El archivo supera el límite de 8 MiB."; return; }
    preview = null;
    decisions = {};
    problem = "";
    try {
      text = await file.text();
      await previewImport();
    } catch (error) { problem = errorText(error); }
  }

  async function previewImport() {
    if (busy) return;
    busy = true;
    problem = "";
    try {
      preview = await request<Preview>(`${knowledgeApi}/catalog/import/preview`, json({ text }, "POST"));
      decisions = {};
    } catch (error) { problem = errorText(error); }
    finally { busy = false; }
  }

  async function applyImport(event: SubmitEvent) {
    event.preventDefault();
    if (!preview || !complete || !affected || busy) return;
    busy = true;
    problem = "";
    message = "";
    try {
      snapshot = await request<Snapshot<Catalog>>(`${knowledgeApi}/catalog/import`, json({
        text, preview: preview.preview, revision: preview.revision, decisions: $state.snapshot(decisions),
      }, "POST"));
      open = false;
      message = "Importación aplicada.";
      await reload();
    } catch (error) { problem = errorText(error); }
    finally { busy = false; }
  }
</script>

<section aria-label="Configuración del catálogo">
  <div class="sectionhead"><h2>Catálogo</h2><button disabled={busy} onclick={reload}>Recargar catálogo</button></div>
  {#if snapshot.error || problem && !open}<p role="alert">{snapshot.error ?? problem}{snapshot.data && snapshot.error ? " · Solo lectura" : ""}</p>{/if}
  {#if message}<p role="status">{message}</p>{/if}
  {#if snapshot.revision}<p class="small revision">Revisión: <code>{snapshot.revision}</code></p>{/if}
  {#if summary && Object.keys(summary.scopes).length}
    <div class="table-wrap"><table>
      <caption>Resumen por ámbito</caption>
      <thead><tr><th>Ámbito</th><th>Total</th><th>Activas</th><th>Ocultas</th><th>Funciona</th><th>No funciona</th><th>Sin verificar (-)</th></tr></thead>
      <tbody>{#each Object.entries(summary.scopes) as [scope, row] (scope)}
        <tr><th scope="row">{scopeNames[scope as Scope]}</th><td>{row.total}</td><td>{row.active}</td><td>{row.hidden}</td><td>{row.working}</td><td>{row.broken}</td><td>{row.unknown}</td></tr>
      {/each}</tbody>
    </table></div>
    <p class="hint">«Ocultas» incluye las fichas no funcionales que no aparecen por defecto. Los estados de funcionamiento son independientes.</p>
  {/if}
  <div class="actions">
    <button disabled={!snapshot.data} onclick={() => downloadJson("tools.json", snapshot.data)}>Exportar catálogo JSON</button>
    <button disabled={!summary || !Object.keys(summary.scopes).length} onclick={() => downloadJson("resumen-catalogo.json", summary)}>Exportar resumen JSON</button>
    <button disabled={!snapshot.data || !!snapshot.error} onclick={() => { open = true; problem = ""; }}>Importar catálogo JSON</button>
  </div>
</section>

<Modal bind:open title="Importar catálogo JSON" wide onclose={() => { text = ""; preview = null; decisions = {}; problem = ""; }}>
  <form onsubmit={applyImport}>
    <label class="field"><span>Archivo JSON</span><input type="file" accept="application/json,.json" disabled={busy} onchange={(event) => readImport(event.currentTarget.files?.[0])} /></label>
    <p>La vista previa no escribe en disco. Revisa cada alta, cambio y eliminación por ID. «Conservar» mantiene el valor actual.</p>
    {#if problem}<p role="alert">{problem}</p>{/if}
    {#if preview}
      <p class="small">{preview.changes.length} diferencias · {affected} seleccionadas para aplicar</p>
      {#if preview.changes.length}
        <div class="actions"><button type="button" onclick={() => { decisions = Object.fromEntries(preview?.changes.map(row => [row.key, "keep"]) ?? []); }}>Conservar todas por defecto</button></div>
        <div class="table-wrap scroll"><table>
          <thead><tr><th>Registro</th><th>Diferencia</th><th>Decisión</th></tr></thead>
          <tbody>{#each preview.changes as row (row.key)}
            <tr><th scope="row">{row.name}<div class="small">{row.kind === "category" ? "Categoría" : "Herramienta"} · {row.id} · {scopeNames[row.scope]}</div></th>
              <td>{labels[row.change]}{#if row.previous_scope && row.previous_scope !== row.scope}<div class="small">{scopeNames[row.previous_scope]} → {scopeNames[row.scope]}</div>{/if}
                {#if Object.keys(row.values).length}<details><summary>Comparar valores</summary>
                  {#each Object.entries(row.values) as [field, [before, after]] (field)}
                    <div class="change-value"><strong>{fields[field] ?? field}:</strong> {display(before)} → {display(after)}</div>
                  {/each}
                </details>{/if}</td>
              <td><select aria-label={`Decisión para ${row.name} (${row.id})`} bind:value={decisions[row.key]} required>
                <option value="" disabled>Elegir</option><option value="keep">Conservar</option>
                {#if row.change === "scope_conflict"}<option value="replace_scope">Confirmar cambio de ámbito</option>
                {:else}<option value="apply">Aplicar {labels[row.change].toLocaleLowerCase("es")}</option>{/if}
              </select></td>
            </tr>
          {/each}</tbody>
        </table></div>
      {:else}<p>El archivo no cambia el catálogo actual.</p>{/if}
    {/if}
    <div class="actions">
      <button class="primary" disabled={busy || !complete || !affected}>Confirmar importación</button>
      {#if text}<button type="button" onclick={previewImport} disabled={busy}>Regenerar vista previa</button>{/if}
      <button type="button" onclick={() => { open = false; }}>Cancelar</button>
    </div>
  </form>
</Modal>

<style>
  .scroll { max-height: 23rem; overflow: auto; }
  .revision { overflow-wrap: anywhere; }
  .actions { margin-top: var(--space-3); }
  .change-value { overflow-wrap: anywhere; white-space: pre-wrap; }
</style>
