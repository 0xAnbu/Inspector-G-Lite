<script lang="ts">
  import { confirmAction } from "./confirm.svelte";
  import Modal from "../components/ui/Modal.svelte";
  import { json, request, type Scope } from "./api";
  import {
    fields, sections, setItem, staleLabels, stateLabels,
    type CaseToolCounts, type Field, type Impact, type Regeneration, type Report, type ReportListItem,
    type Section, type Selection,
  } from "./reportTypes";

  let { caseId, scope }: { caseId?: string; scope: Scope } = $props();
  let base = $derived(caseId ? `/api/cases/${encodeURIComponent(caseId)}/reports` : "");
  let items = $state<ReportListItem[]>([]);
  let caseTools = $state<CaseToolCounts[]>([]);
  let report = $state<Report>();
  let title = $state("");
  let tab = $state<"view" | "edit">("view");
  let manual = $state<Partial<Record<Section, string>>>({});
  let dirty = $derived(!!report && (title !== report.title || sections.some(([key]) =>
    (manual[key] ?? "") !== (report?.sections[key] ?? ""))));
  let busy = $state(false);
  let loading = $state(false);
  let error = $state("");
  let success = $state("");

  let createOpen = $state(false);
  let deleteOpen = $state(false);
  let newTitle = $state("");
  let linkedEvidence = $state(evidenceParam());
  let onlyLinkedEvidence = $state(false);
  let selectionOpen = $state(false);
  let selection = $state<Selection>({evidence_ids: [], omit_fields: {}, include_attachments: []});
  let impactOpen = $state(false);
  let impact = $state<Impact>();
  let regeneration = $state<Regeneration>();
  let previewOpen = $state(false);
  let previewHtml = $state("");
  let frame = $state<HTMLIFrameElement>();
  let frameReady = $state(false);
  let pdf = $state<File>();
  let pdfInput = $state<HTMLInputElement>();
  let reportPath = $derived(report ? `${base}/${encodeURIComponent(report.id)}` : "");
  let printPath = $derived(report ? `${reportPath}/print?revision=${encodeURIComponent(report.updated_at)}` : "");

  function evidenceParam() {
    return new URLSearchParams(window.location.hash.split("?")[1]).get("evidence");
  }

  function fail(problem: unknown) {
    error = problem instanceof Error ? problem.message : "No se pudo completar la operación";
  }

  $effect(() => {
    const path = base;
    const active = caseId;
    const activeScope = scope;
    report = undefined;
    items = [];
    caseTools = [];
    error = "";
    success = "";
    busy = false;
    createOpen = false;
    deleteOpen = false;
    selectionOpen = false;
    impactOpen = false;
    previewOpen = false;
    loading = !!path;
    if (!active || !path) return;
    const controller = new AbortController();
    const options = {signal: controller.signal};
    request<ReportListItem[]>(`${path}?scope=${activeScope}`, options).then(result => {
      if (controller.signal.aborted) return;
      items = result;
      if (result.length) void open(result[0].id);
    }).catch(problem => { if (!controller.signal.aborted) fail(problem); }).finally(() => {
      if (!controller.signal.aborted) loading = false;
    });
    request<{tools: CaseToolCounts[]}>(`/api/statistics?case_id=${encodeURIComponent(active)}&scope=${activeScope}`, options)
      .then(result => { if (!controller.signal.aborted) caseTools = result.tools; })
      .catch(problem => { if (!controller.signal.aborted) fail(problem); });
    return () => controller.abort();
  });

  function install(data: Report, refreshFrame = true) {
    if (refreshFrame) frameReady = false;
    // A chosen PDF belongs to the open report: keep it when the same report is reloaded.
    if (report?.id !== data.id) {
      pdf = undefined;
      if (pdfInput) pdfInput.value = "";
    }
    report = data;
    title = data.title;
    manual = {...data.sections};
  }

  function updateList(data: ReportListItem) {
    items = [{id: data.id, title: data.title, updated_at: data.updated_at}, ...items.filter(item => item.id !== data.id)];
  }

  async function act(run: (current: () => boolean) => Promise<void>) {
    if (busy) return;
    const path = base, selectedScope = scope;
    const current = () => base === path && scope === selectedScope;
    busy = true;
    error = "";
    success = "";
    try { await run(current); }
    catch (problem) { if (current()) fail(problem); }
    finally { if (current()) busy = false; }
  }

  async function open(id: string) {
    if (dirty && !await confirmAction("¿Descartar las ediciones no guardadas?")) return;
    const path = `${base}/${encodeURIComponent(id)}`;
    void act(async current => {
      const data = await request<Report>(path);
      if (current()) install(data, report?.id !== data.id || report.updated_at !== data.updated_at);
    });
  }

  async function beginCreate() {
    if (dirty && !await confirmAction("¿Descartar las ediciones no guardadas?")) return;
    newTitle = "";
    onlyLinkedEvidence = !!linkedEvidence;
    createOpen = true;
  }

  function create() {
    void act(async current => {
      const requested = onlyLinkedEvidence && linkedEvidence ? {evidence_ids: [linkedEvidence]} : undefined;
      const data = await request<Report>(base, json({title: newTitle, scope, selection: requested}));
      if (!current()) return;
      updateList(data);
      install(data);
      createOpen = false;
      success = "Borrador creado";
      await refreshStats(current);
    });
  }

  async function refreshStats(current: () => boolean) {
    if (!caseId) return;
    const result = await request<{tools: CaseToolCounts[]}>(`/api/statistics?case_id=${encodeURIComponent(caseId)}&scope=${scope}`);
    if (current()) caseTools = result.tools;
  }

  function save() {
    void act(async current => {
      const data = await request<Report>(reportPath, json({title, sections: manual}, "PATCH"));
      if (!current()) return;
      updateList(data);
      install(data);
      success = "Borrador guardado";
    });
  }

  function preview() {
    void act(async current => {
      const result = await request<{html: string}>(`${reportPath}/preview`, json({title, sections: manual}));
      if (!current()) return;
      previewHtml = result.html;
      previewOpen = true;
    });
  }

  function beginSelection(includeLinked = false) {
    void act(async current => {
      const data = await request<Report>(reportPath);
      if (!current()) return;
      install(data, report?.updated_at !== data.updated_at);
      selection = $state.snapshot(data.selection);
      if (includeLinked && linkedEvidence && data.options.some(item => item.id === linkedEvidence)) {
        selection.evidence_ids = setItem(selection.evidence_ids, linkedEvidence, true);
      }
      selectionOpen = true;
    });
  }

  function previewIndex(event: Event) {
    const doc = (event.currentTarget as HTMLIFrameElement).contentDocument;
    // srcdoc otherwise resolves fragment links against the embedding SPA's URL.
    doc?.querySelectorAll<HTMLAnchorElement>("nav a[href^='#']").forEach(anchor => {
      anchor.addEventListener("click", click => {
        const target = doc.getElementById(anchor.getAttribute("href")?.slice(1) ?? "");
        if (target) {
          click.preventDefault();
          target.scrollIntoView();
        }
      });
    });
  }

  function omitField(id: string, field: Field, omit: boolean) {
    selection.omit_fields[id] = setItem(selection.omit_fields[id] ?? [], field, omit);
  }

  function review(change: Regeneration) {
    void act(async current => {
      const result = await request<Impact>(`${reportPath}/preview`, json(change));
      if (!current()) return;
      regeneration = change;
      impact = result;
      selectionOpen = false;
      impactOpen = true;
    });
  }

  function regenerate() {
    if (!impact || !regeneration) return;
    const body = {...regeneration, token: impact.token};
    void act(async current => {
      const data = await request<Report>(`${reportPath}/regenerate`, json(body));
      if (!current()) return;
      updateList(data);
      install(data);
      impactOpen = false;
      success = "Bloque regenerado";
      await refreshStats(current);
    });
  }

  function remove() {
    const id = report?.id;
    void act(async current => {
      await request<void>(`${reportPath}?confirm=true`, {method: "DELETE"});
      if (!current()) return;
      items = items.filter(item => item.id !== id);
      report = undefined;
      deleteOpen = false;
      success = "Informe eliminado";
      await refreshStats(current);
    });
  }

  function attach() {
    if (!pdf) return;
    const form = new FormData();
    form.set("file", pdf);
    void act(async current => {
      const path = reportPath;
      await request(`${path}/pdf`, {method: "POST", body: form});
      const data = await request<Report>(path);
      if (!current()) return;
      install(data, false);
      if (pdfInput) pdfInput.value = "";
      success = "PDF conservado";
    });
  }
</script>

<svelte:window onhashchange={() => {linkedEvidence = evidenceParam();}} />

<header class="title">
  <div>
    <div class="eyebrow">03 / Entrega</div>
    <h1>Informes</h1>
    <p>Selecciona las evidencias del informe, redacta sus secciones y revisa el resultado antes de exportarlo.</p>
  </div>
</header>

{#if error}<p class="message" role="alert">{error}</p>{/if}
{#if success}<p class="message" role="status">{success}</p>{/if}

{#if !caseId}
  <p>Seleccione un expediente para crear o abrir informes.</p>
{:else}
  <section class="panel" aria-label="Informes del expediente">
    <div class="row">
      <h2>Informes del expediente</h2>
      <button type="button" class="primary" disabled={busy || loading} onclick={beginCreate}>Nuevo informe</button>
    </div>
    {#if loading}<p role="status">Cargando informes…</p>
    {:else if items.length === 0}<p>Todavía no hay informes en este ámbito.</p>
    {:else}
      <ul class="reports">
        {#each items as item (item.id)}
          <li><button type="button" disabled={busy} aria-pressed={report?.id === item.id} onclick={() => open(item.id)}>{item.title}</button></li>
        {/each}
      </ul>
    {/if}
  </section>

  <details class="panel">
    <summary>Estadísticas del expediente</summary>
    {#if caseTools.length}
      <ul>
        {#each caseTools as tool (tool.tool_id)}
          <li>{tool.tool_name || tool.tool_id}: {tool.validated_evidence} validadas, {tool.active_evidence} activas,
            {tool.reports} informes y {tool.executions} ejecuciones</li>
        {/each}
      </ul>
    {:else}<p>No hay herramientas asociadas a este expediente y ámbito.</p>{/if}
  </details>

  {#if report}
    <section class="panel report-panel" aria-label="Informe">
      <div class="tabs" role="tablist" aria-label="Modo del informe">
        <button type="button" role="tab" id="tab-view" aria-controls="panel-view" aria-selected={tab === "view"} tabindex={tab === "view" ? 0 : -1} onclick={() => (tab = "view")}>Vista</button>
        <button type="button" role="tab" id="tab-edit" aria-controls="panel-edit" aria-selected={tab === "edit"} tabindex={tab === "edit" ? 0 : -1} onclick={() => (tab = "edit")}>Edición{dirty ? " ·" : ""}</button>
      </div>
      <div role="tabpanel" id="panel-view" aria-labelledby="tab-view" hidden={tab !== "view"}>
      <div class="row actions">
        <span class="small">Documento guardado</span>
        <a href={`${reportPath}/print`} target="_blank" rel="noopener noreferrer">Abrir vista imprimible</a>
        <a href={`${reportPath}/print?download=true`} download>Descargar HTML</a>
        <button type="button" class="primary" disabled={busy || dirty || !frameReady} onclick={() => frame?.contentWindow?.print()}>Imprimir / PDF</button>
      </div>
      {#key printPath}
        <iframe title="Documento guardado" src={printPath} sandbox="allow-same-origin allow-modals"
          bind:this={frame} onload={() => {frameReady = true;}}></iframe>
      {/key}
      </div>
      <div role="tabpanel" id="panel-edit" aria-labelledby="tab-edit" hidden={tab !== "edit"}>
      {#if report.stale.length}
        <p role="status" class="message">Las fuentes del borrador necesitan revisión. El documento guardado no se ha modificado.</p>
        <ul>
          {#each report.stale as link (link.id)}
            <li>{report.options.find(item => item.id === link.id)?.title ?? `Evidencia ${link.id.slice(0, 8)}`} — {staleLabels[link.status]}
              {#if link.related_id}→ {report.options.find(item => item.id === link.related_id)?.title ?? link.related_id}{/if}</li>
          {/each}
        </ul>
      {/if}
      <label class="field">Título del informe <input type="text" bind:value={title} maxlength="250" required /></label>
      <div class="manual">
        {#each sections as [key, label] (key)}
          <label class="field">{label}
            <textarea bind:value={manual[key]} maxlength="32000" rows="3"></textarea>
          </label>
        {/each}
      </div>
      <div class="row actions">
        <button type="button" disabled={busy || !title.trim()} onclick={save}>Guardar borrador</button>
        <button type="button" disabled={busy || !title.trim()} onclick={preview}>Previsualizar cambios</button>
        <button type="button" disabled={busy || dirty} onclick={() => beginSelection()}>Selección y omisiones</button>
        {#if linkedEvidence && report.options.some(item => item.id === linkedEvidence)}
          <button type="button" disabled={busy || dirty} onclick={() => beginSelection(true)}>Incluir evidencia enlazada</button>
        {/if}
        <button type="button" disabled={busy || dirty} onclick={() => review({block: "scope"})}>Regenerar alcance</button>
        <button type="button" class="danger" disabled={busy} onclick={() => {deleteOpen = true;}}>Eliminar informe</button>
      </div>
      {#if dirty}<p>Guarde el texto antes de imprimir o regenerar datos del expediente.</p>{/if}
      </div>
    </section>

    <section class="panel" aria-label="Copias PDF del informe">
      <h2>Copias PDF del informe</h2>
      <p>Guarde el PDF en el diálogo de impresión del navegador. Si quiere conservar una copia aquí, adjunte después el archivo que guardó.</p>
      <div class="row">
        <label class="field">Seleccionar PDF <input type="file" accept="application/pdf,.pdf" bind:this={pdfInput}
          onchange={event => {pdf = event.currentTarget.files?.[0];}} /></label>
        <button type="button" disabled={!pdf || busy || dirty} onclick={attach}>Conservar PDF</button>
      </div>
      {#if report.pdfs.length}
        <ul>
          {#each report.pdfs as item (item.id)}
            <li><a href={`${reportPath}/files/${encodeURIComponent(item.id)}`} download>{item.name}</a> · {item.size.toLocaleString("es")} bytes</li>
          {/each}
        </ul>
      {/if}
    </section>
  {/if}
{/if}

<Modal bind:open={createOpen} title="Nuevo informe">
  <form onsubmit={event => {event.preventDefault(); create();}}>
    <label class="field">Título <input required maxlength="250" bind:value={newTitle} /></label>
    <p>El borrador selecciona las evidencias validadas y pendientes de este ámbito. Puede modificar la selección después.</p>
    {#if linkedEvidence}
      <label><input type="checkbox" bind:checked={onlyLinkedEvidence} /> Empezar solo con la evidencia enlazada</label>
    {/if}
    {#if error}<p role="alert">{error}</p>{/if}
    <button class="primary" disabled={busy || !newTitle.trim()}>Crear borrador</button>
  </form>
</Modal>

<Modal bind:open={deleteOpen} title="Eliminar informe">
  <p>Se eliminarán «{report?.title}» y sus copias adjuntas, pero no las evidencias ni los demás informes.</p>
  {#if error}<p role="alert">{error}</p>{/if}
  <button type="button" class="danger" disabled={busy} onclick={remove}>Confirmar eliminación</button>
</Modal>

<Modal bind:open={selectionOpen} title="Selección y omisiones" wide>
  <p>Las omisiones solo afectan al documento. El HTML incrusta cada imagen seleccionada; deje fuera las imágenes sensibles.
    Una evidencia descartada se identifica siempre como no válida.</p>
  {#if report?.stale.length}
    <p>Al regenerar, las fuentes eliminadas se excluirán y las agrupadas apuntarán al destino. Las evidencias nuevas no se seleccionan automáticamente.</p>
  {/if}
  {#each report?.options ?? [] as item (item.id)}
    <div class="option">
      <label>
        <input type="checkbox" checked={selection.evidence_ids.includes(item.id)}
          onchange={event => {selection.evidence_ids = setItem(selection.evidence_ids, item.id, event.currentTarget.checked);}} />
        Incluir {item.title || "evidencia sin título"} · {stateLabels[item.state]}
      </label>
      {#if selection.evidence_ids.includes(item.id)}
        <details>
          <summary>Campos e imágenes</summary>
          <div class="omissions">
            {#each fields as [key, label] (key)}
              <label>
                <input type="checkbox" aria-label={`Omitir ${label} de ${item.title}`}
                  checked={selection.omit_fields[item.id]?.includes(key) ?? false}
                  onchange={event => omitField(item.id, key, event.currentTarget.checked)} />
                Omitir {label}
              </label>
            {/each}
            {#each item.attachments as image (image.id)}
              <label><input type="checkbox" checked={selection.include_attachments.includes(image.id)}
                onchange={event => {selection.include_attachments = setItem(selection.include_attachments, image.id, event.currentTarget.checked);}} />
                Incluir {image.name}
              </label>
            {/each}
          </div>
        </details>
      {/if}
    </div>
  {:else}
    <p>No hay evidencias en este ámbito.</p>
  {/each}
  {#if error}<p role="alert">{error}</p>{/if}
  <button type="button" class="primary" disabled={busy} onclick={() => review({block: "evidence", selection: $state.snapshot(selection)})}>Revisar impacto</button>
</Modal>

<Modal bind:open={impactOpen} title="Vista de impacto" wide>
  {#if impact}
    {#if regeneration?.block === "evidence"}
      <p>Evidencias: {impact.impact.added} añadidas, {impact.impact.removed} retiradas y {impact.impact.changed} actualizadas.
        Se actualizarán también las cifras y métodos derivados de la selección. Se conserva todo el texto manual.</p>
    {:else}
      <p>{impact.impact.scope_changed ? "Se actualiza el nombre del expediente." : "El alcance no cambia."}
        Se conserva el resto del documento y todo el texto manual.</p>
    {/if}
    {#if error}<p role="alert">{error}</p>{/if}
    <iframe title="Resultado después de regenerar" srcdoc={impact.html} sandbox="allow-same-origin" onload={previewIndex}></iframe>
    <button type="button" class="primary" disabled={busy} onclick={regenerate}>Confirmar regeneración</button>
  {/if}
</Modal>

<Modal bind:open={previewOpen} title="Vista previa de cambios" wide>
  <p>Esta revisión no cambia el borrador guardado.</p>
  <iframe title="Documento con los cambios sin guardar" srcdoc={previewHtml} sandbox="allow-same-origin" onload={previewIndex}></iframe>
</Modal>

<style>
  .tabs { display: flex; gap: 0; margin: -22px -24px 20px; border-bottom: 1px solid #3c4c62; }
  .tabs button { min-height: 44px; border: 0; border-right: 1px solid #3c4c62; border-radius: 0; background: transparent; color: var(--muted); padding: 10px 22px; }
  .tabs button[aria-selected="true"] { color: var(--a); background: #e8ff4812; box-shadow: inset 0 -2px var(--a); }
  .panel { margin-block: 0 22px; padding: 22px 24px; background: #111925; border: 1px solid #3c4c62; border-radius: var(--radius); min-width: 0; }
  .row { display: flex; align-items: center; gap: 10px 12px; flex-wrap: wrap; }
  .row h2 { margin: 0; margin-inline-end: auto; }
  .actions { margin-block: .75rem; }
  .reports { display: flex; gap: .55rem; flex-wrap: wrap; list-style: none; padding: 0; margin-block-end: 0; }
  .reports button { max-width: 100%; overflow-wrap: anywhere; }
  [aria-pressed="true"] { border-color: var(--a); color: var(--a); background: #e8ff4815; box-shadow: inset 0 -2px var(--a); }
  .field { display: grid; gap: .4rem; margin-block: .75rem; min-width: 0; }
  .field input, textarea { min-width: 0; width: 100%; }
  textarea { resize: vertical; }
  .manual { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 20rem),1fr)); gap: 0 .75rem; }
  iframe { display: block; width: 100%; height: 65vh; margin-block: .75rem; border: 1px solid var(--line); background: var(--panel); }
  .option { border-block-start: 1px solid var(--line); padding-block: .65rem; overflow-wrap: anywhere; }
  .omissions { display: grid; grid-template-columns: repeat(auto-fit,minmax(min(100%, 11rem),1fr)); gap: .25rem .75rem; }
  summary { cursor: pointer; }
  .message { border-left: 3px solid var(--line); padding-inline: .75rem; }
</style>
