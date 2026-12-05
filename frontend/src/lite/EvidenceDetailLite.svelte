<script lang="ts">
  import { confirmAction } from "./confirm.svelte";
  import { request, json, type Scope } from "./api";
  import { types } from "./knowledge";
  import { describe, evidencePath, isRaster, kindName, kinds, methods, stamp, stateClass, states,
           type EvidenceDetail, type EvidenceRow, type EvidenceState } from "./evidence";

  let { caseId, scope, item, onupdate, ondelete, onopen }: {
    caseId: string; scope: Scope; item: EvidenceDetail;
    onupdate: (row: EvidenceDetail) => void; ondelete: () => void; onopen: (id: string) => void;
  } = $props();
  let busy = $state(false);
  let error = $state("");
  let panel = $state<"edit" | "validate" | "merge" | "split" | null>(null);
  let method = $state<keyof typeof methods | "">("");
  let confidence = $state<number | undefined>();
  let editTitle = $state("");
  let editDescription = $state("");
  let editUrl = $state("");
  let editSource = $state("");
  let editKind = $state("");
  let editTool = $state("");
  let editToolId = $state("");
  let editToolVersion = $state("");
  let editRevision = $state(0);
  let candidates = $state<Pick<EvidenceRow, "id" | "title" | "kind" | "state">[]>([]);
  let ids = $state<string[]>([]);
  let attachmentIds = $state<string[]>([]);
  let preview = $state<string | null>(null);
  let dragging = $state(false);

  const path = (suffix = "", filters: Record<string, string> = {}) =>
    evidencePath(caseId, scope, "/" + encodeURIComponent(item.id) + suffix, filters);

  async function mutate(fn: () => Promise<void>, after = true) {
    if (busy) return;
    error = "";
    busy = true;
    try {
      await fn();
      if (after) panel = null;
    } catch (reason) {
      error = describe(reason);
    } finally {
      busy = false;
    }
  }

  function edit() {
    editTitle = item.title;
    editDescription = item.description;
    editUrl = item.url ?? "";
    editSource = item.source === item.url ? "" : item.source ?? "";
    editKind = item.kind;
    editTool = item.tool_name ?? "";
    editToolId = item.tool_id ?? "";
    editToolVersion = item.tool_version ?? "";
    editRevision = item.revision;
    confidence = item.confidence ?? undefined;
    panel = panel === "edit" ? null : "edit";
  }

  function save() {
    const payload = {title: editTitle, description: editDescription, url: editUrl || null,
                     source: editSource || null, kind: editKind, tool_name: editTool || null,
                     tool_id: editToolId || null, tool_version: editToolVersion || null,
                     confidence: confidence ?? null, revision: editRevision};
    return mutate(async () => onupdate(await request<EvidenceDetail>(path(), json(payload, "PATCH"))));
  }

  function review(state: EvidenceState) {
    const payload = state === "validated" ? {state, method, confidence: confidence ?? null} : {state};
    return mutate(async () => onupdate(await request<EvidenceDetail>(path("/state"), json(payload))));
  }

  function showValidation() {
    method = item.validation_method ?? "";
    confidence = item.confidence ?? undefined;
    panel = panel === "validate" ? null : "validate";
  }

  async function remove() {
    if (!await confirmAction("¿Eliminar esta evidencia definitivamente? Se quitarán sus adjuntos y referencias activas. Los informes ya guardados conservarán sus instantáneas.")) return;
    return mutate(async () => {
      await request<void>(path("", {confirm: "true"}), {method: "DELETE"});
      ondelete();
    });
  }

  function mergeWith(selected: string[] = []) {
    ids = selected;
    candidates = item.suggestions;
    panel = "merge";
    return mutate(async () => {
      candidates = (await request<EvidenceRow[]>(evidencePath(caseId, scope, "", {state: "all"}))).filter(row => row.id !== item.id);
    }, false);
  }

  async function merge() {
    if (!ids.length || !await confirmAction("¿Agrupar las evidencias seleccionadas? Se conservarán observaciones y adjuntos; revisa las selecciones de informes.")) return;
    return mutate(async () => onupdate(await request<EvidenceDetail>(path("/merge"), json({source_ids: ids, confirm: true}))));
  }

  async function split() {
    if (!ids.length || !await confirmAction("¿Separar las observaciones seleccionadas en una nueva evidencia pendiente?")) return;
    return mutate(async () => {
      const created = await request<EvidenceDetail>(path("/split"), json({observation_ids: ids, attachment_ids: attachmentIds, confirm: true}));
      onopen(created.id);
    });
  }

  function attach(files?: FileList | null) {
    if (!files?.length) return;
    const uploads = new FormData();
    for (const file of files) uploads.append("files", file);
    return mutate(async () => onupdate(await request<EvidenceDetail>(path("/attachments"), {method: "POST", body: uploads})), false);
  }
  // Starting data of the executions that produced this evidence (manual evidence has none).
  const queries = $derived.by(() => {
    const seen = new Map<string, { kind: string; value: string }>();
    for (const observation of item.observations) {
      const query = (observation.data as { query?: { kind?: unknown; value?: unknown } }).query;
      if (typeof query?.kind === "string" && typeof query.value === "string") seen.set(`${query.kind}\u0000${query.value}`, { kind: query.kind, value: query.value });
    }
    return [...seen.values()];
  });
</script>

<div class="summary">
  <span class={`badge ${stateClass(item.state)}`}>{states[item.state]}</span>
  <span class="badge">{item.observation_count} observaciones</span>
  <span class="badge">{item.source_count} fuentes distintas</span>
</div>
{#if item.notice}<p class="notice" role="status">{item.notice}</p>{/if}
<p class="description">{item.description}</p>
<dl>
  {#each queries as query (query.kind + query.value)}
    <dt>Dato de partida ({(types[query.kind as keyof typeof types] ?? query.kind).toLowerCase()})</dt><dd class="query">{query.value}</dd>
  {/each}
  <dt>URL de la fuente</dt><dd>{#if item.url}<a href={item.url} target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">{item.url}</a>{:else}Sin URL{/if}</dd>
  <dt>Procedencia</dt><dd>{item.source || "Desconocida"}</dd>
  <dt>Adquisición</dt><dd>{stamp(item.acquired_at)}</dd>
  <dt>Confianza</dt><dd>{item.confidence === null ? "No indicada" : `${item.confidence}/100`}</dd>
  <dt>Método de validación</dt><dd>{item.validation_method ? `${methods[item.validation_method]} · ${stamp(item.validated_at)}` : "Sin validar"}</dd>
</dl>
<div class="actions">
  <button type="button" onclick={edit} disabled={busy}>Editar</button>
  {#if item.state === "discarded"}
    <button type="button" onclick={() => review("pending")} disabled={busy}>Restaurar a pendiente</button>
  {:else}
    <button type="button" class="primary" onclick={showValidation} disabled={busy}>{item.state === "validated" ? "Cambiar validación" : "Validar"}</button>
    <button type="button" onclick={() => review("discarded")} disabled={busy}>Descartar</button>
  {/if}
  <button type="button" onclick={() => mergeWith()} disabled={busy}>Agrupar evidencias</button>
  {#if item.observations.length > 1}
    <button type="button" disabled={busy} onclick={() => { panel = panel === "split" ? null : "split"; ids = []; attachmentIds = []; }}>Separar observaciones</button>
  {/if}
  <a href={`#/informes?evidence=${encodeURIComponent(item.id)}`}>Seleccionar para un informe</a>
  <button type="button" class="danger" onclick={remove} disabled={busy}>Eliminar evidencia</button>
</div>
{#if error}<p role="alert" class="danger">{error}</p>{/if}
{#if panel === "edit"}
  <form class="box editor" onsubmit={(event) => { event.preventDefault(); void save(); }}>
    <h3>Editar evidencia</h3>
    <label>Título <input bind:value={editTitle} required maxlength="300" /></label>
    <label>Descripción <textarea rows="4" bind:value={editDescription} required maxlength="16000"></textarea></label>
    <label>URL <input type="url" bind:value={editUrl} maxlength="4000" /></label>
    <label>Procedencia <input bind:value={editSource} maxlength="4000" placeholder="Necesaria si no hay URL" /></label>
    <label>Tipo
      <select bind:value={editKind}>
        {#if !(editKind in kinds)}<option value={editKind}>{editKind}</option>{/if}
        {#each Object.entries(kinds).filter(([id]) => id !== "evidence") as [id, label] (id)}<option value={id}>{label}</option>{/each}
      </select>
    </label>
    <label>Herramienta <input bind:value={editTool} maxlength="300" /></label>
    <label>ID de la herramienta <input bind:value={editToolId} maxlength="180" /></label>
    <label>Versión <input bind:value={editToolVersion} maxlength="180" /></label>
    <label>Confianza (0–100, opcional) <input type="number" min="0" max="100" bind:value={confidence} /></label>
    <div class="actions"><button type="submit" class="primary" disabled={busy}>Guardar cambios</button><button type="button" onclick={() => (panel = null)}>Cancelar</button></div>
  </form>
{:else if panel === "validate"}
  <form class="box editor" onsubmit={(event) => { event.preventDefault(); void review("validated"); }}>
    <label>Método de validación
      <select bind:value={method} required>
        <option value="">Selecciona el método utilizado</option>
        {#each Object.entries(methods) as [id, label] (id)}<option value={id}>{label}</option>{/each}
      </select>
    </label>
    <label>Confianza (0–100, opcional) <input type="number" min="0" max="100" bind:value={confidence} /></label>
    <div class="actions"><button type="submit" class="primary" disabled={busy}>Confirmar validación</button><button type="button" onclick={() => (panel = null)}>Cancelar</button></div>
  </form>
{:else if panel === "merge"}
  <fieldset class="box editor"><legend>Evidencias que se incorporarán a esta ficha</legend>
    {#if !candidates.length}<p>No hay otras evidencias en este ámbito.</p>{/if}
    {#each candidates as candidate (candidate.id)}
      <label class="choice"><input type="checkbox" value={candidate.id} bind:group={ids} /> {candidate.title} · {kindName(candidate.kind)} · {states[candidate.state]}</label>
    {/each}
    <div class="actions"><button type="button" class="primary" disabled={busy || !ids.length} onclick={merge}>Confirmar agrupación</button><button type="button" onclick={() => (panel = null)}>Cancelar</button></div>
  </fieldset>
{:else if panel === "split"}
  <fieldset class="box editor"><legend>Observaciones que pasarán a la nueva evidencia</legend>
    {#each item.observations as observation (observation.id)}
      <label class="choice"><input type="checkbox" value={observation.id} bind:group={ids} /> {observation.tool_name || "Manual"} · {observation.title} · {stamp(observation.observed_at)}</label>
    {/each}
    <p>Los adjuntos de las observaciones seleccionadas se moverán con ellas.</p>
    {#each item.attachments.filter(attachment => !attachment.observation_id) as attachment (attachment.id)}
      <label class="choice"><input type="checkbox" value={attachment.id} bind:group={attachmentIds} /> Mover {attachment.name}</label>
    {/each}
    <div class="actions"><button type="button" class="primary" disabled={busy || !ids.length || ids.length === item.observations.length} onclick={split}>Confirmar separación</button><button type="button" onclick={() => (panel = null)}>Cancelar</button></div>
  </fieldset>
{/if}

{#if item.suggestions.length && panel !== "merge"}
  <section>
    <h3>Posibles agrupaciones</h3>
    <p>Comparten la URL, no necesariamente el hecho. Comprueba el contenido antes de agrupar.</p>
    <ul>{#each item.suggestions as suggested (suggested.id)}<li>
      <button type="button" onclick={() => onopen(suggested.id)}>{suggested.title}</button>
      <button type="button" onclick={() => mergeWith([suggested.id])} disabled={busy}>Revisar agrupación</button>
    </li>{/each}</ul>
  </section>
{/if}

<section>
  <h3>Observaciones y procedencia</h3>
  {#each item.observations as observation (observation.id)}
    <details class="observation">
      <summary>{observation.tool_name || "Observación manual"} · {stamp(observation.observed_at)}</summary>
      <p>{observation.title} · {observation.description}</p>
      <dl>
        <dt>Fuente</dt><dd>{observation.source || "Desconocida"}</dd>
        <dt>URL observada</dt><dd>{observation.url || "Sin URL"}</dd>
        <dt>Herramienta</dt><dd>{observation.tool_name || "No indicada"}{observation.tool_id ? ` (${observation.tool_id})` : ""}</dd>
        <dt>Versión</dt><dd>{observation.tool_version || "Desconocida"}</dd>
        <dt>Ejecución</dt><dd>{observation.execution_id || "No indicada"}</dd>
      </dl>
      {#if Object.keys(observation.data).length}<h4>Datos observados</h4><pre>{JSON.stringify(observation.data, null, 2)}</pre>{/if}
      {#if observation.original !== null}<h4>Registro original conservado</h4><pre>{JSON.stringify(observation.original, null, 2)}</pre>{/if}
    </details>
  {/each}
</section>

<section>
  <h3>Adjuntos originales</h3>
  <div class:dragging class="drop" role="group" aria-label="Zona de adjuntos de la evidencia"
    ondragover={(event) => { event.preventDefault(); dragging = true; }} ondragleave={() => (dragging = false)}
    ondrop={(event) => { event.preventDefault(); dragging = false; void attach(event.dataTransfer?.files); }}>
    <label>Adjuntar archivos <input type="file" multiple disabled={busy} onchange={(event) => { void attach(event.currentTarget.files); event.currentTarget.value = ""; }} /></label>
  </div>
  {#if !item.attachments.length}<p>Sin adjuntos.</p>{/if}
  <ul>{#each item.attachments as attachment (attachment.id)}
    {@const suffix = `/attachments/${encodeURIComponent(attachment.id)}`}
    <li>
      <a href={path(suffix)} download={attachment.name}>{attachment.name}</a> · {attachment.size.toLocaleString("es-ES")} bytes · {stamp(attachment.created_at)}
      <button type="button" class="danger" disabled={busy} onclick={async () => {
        if (await confirmAction(`¿Eliminar definitivamente el original «${attachment.name}»?`)) {
          void mutate(async () => onupdate(await request<EvidenceDetail>(path(suffix, {confirm: "true"}), {method: "DELETE"})), false);
        }
      }}>Eliminar adjunto</button>
      {#if isRaster(attachment.media_type)}
        <button type="button" onclick={() => (preview = preview === attachment.id ? null : attachment.id)}>{preview === attachment.id ? "Ocultar vista previa" : "Ver imagen"}</button>
        {#if preview === attachment.id}<img src={path(suffix, {preview: "true"})} alt={attachment.name} loading="lazy" />{/if}
      {/if}
      <div class="digest">SHA-256: <code>{attachment.sha256}</code></div>
    </li>
  {/each}</ul>
</section>

{#if item.validation_history.length}
  <details>
    <summary>Cambios de validación ({item.validation_history.length})</summary>
    <ol>{#each item.validation_history as change}
      <li>{stamp(change.created_at)} · {states[change.previous_state]} → {states[change.state]}{change.method ? ` · ${methods[change.method]}` : ""}</li>
    {/each}</ol>
  </details>
{/if}

<style>
  .summary, .actions { display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; }
  .description { white-space: pre-wrap; color: var(--text); }
  dl { display: grid; grid-template-columns: minmax(7rem, max-content) minmax(0, 1fr); gap: .5rem 1rem; }
  dt { color: var(--muted); }
  dd { margin: 0; overflow-wrap: anywhere; }
  section, .editor, .description, dl, details { margin-block: 1rem; }
  .editor, .editor label:not(.choice) { display: grid; gap: .65rem; }
  .choice { display: flex; align-items: center; gap: .6rem; }
  .editor input:not([type="checkbox"]), .editor textarea, .editor select { width: 100%; }
  .notice { border-left: 3px solid var(--warn); padding-inline: .75rem; }
  .danger { color: var(--bad); }
  .observation, .drop { border: 1px solid var(--line); padding: .8rem; border-radius: 10px; }
  .drop { border-style: dashed; }
  .dragging { border-color: var(--a); }
  summary { cursor: pointer; }
  li { margin-block: .4rem; overflow-wrap: anywhere; }
  .digest { font-size: .85rem; }
  pre { white-space: pre-wrap; overflow-wrap: anywhere; }
  img { display: block; max-width: 100%; max-height: 28rem; object-fit: contain; margin-block: .65rem; }
</style>
