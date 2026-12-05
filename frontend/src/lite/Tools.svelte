<script lang="ts" module>
  import type { Scope } from "./api";
  type Filters = { query: string; cost: string; status: string; integration: string; spain: string; sort: string; favorite: boolean; showAll: boolean; input: string };
  const defaults = (): Filters => ({ query: "", cost: "all", status: "all", integration: "all", spain: "all", sort: "name", favorite: false, showAll: false, input: "all" });
  const remembered: Record<Scope, Filters> = { people: defaults(), companies: defaults() };
  const folded: Record<Scope, Set<string>> = { people: new Set(), companies: new Set() };
</script>

<script lang="ts">
  import Modal from "../components/ui/Modal.svelte";
  import { json, request } from "./api";
  import KnowledgeToolForm from "./KnowledgeToolForm.svelte";
  import { blankTool, costs, errorText, fold, geographies, integrations, knowledgeApi, param, scopeNames, statuses,
    templateDestination, toolFields, toolTypes, types, withParam, yesNo, type Catalog, type Entry, type InputType, type Snapshot, type ToolType,
    type Statistics, type ToolFields } from "./knowledge";

  let { caseId, scope }: { caseId?: string; scope: Scope } = $props();
  let snapshot = $state<Snapshot<Catalog>>({ revision: null, data: null, error: null });
  let stats = $state<Statistics | null>(null);
  let statsError = $state("");
  let loadError = $state("");
  let saved = $state("");
  let problem = $state("");
  let busy = $state(false);
  let filters = $state<Filters>(defaults());
  let collapsed = $state<string[]>([]);
  let selection = $state(false);
  let selected = $state<string[]>([]);
  let detailOpen = $state(false);
  let detailId = $state("");
  let consentOpen = $state(false);
  let authorized = $state(false);
  let value = $state("");
  let editorOpen = $state(false);
  let editor = $state<"new" | "edit" | "bulk" | "copy" | "delete-tool" | "reset">("new");
  let editorRev = $state<string | null>(null);
  let editorId = $state("");
  let seed = $state<ToolFields>(blankTool());
  let recordName = $state("");
  let loaded = 0;
  let statsLoaded = 0;
  const collator = new Intl.Collator("es", { numeric: true, sensitivity: "base" });
  const costOrder = { free: 0, freemium: 1, paid: 2 };
  let writable = $derived(!!snapshot.data && !snapshot.error && !busy);
  // A tool's category is the data type it accepts; tools without one are listed last for review.
  const groupIds = [...Object.keys(toolTypes), "none"] as (ToolType | "none")[];
  const groupName = (id: ToolType | "none") => id === "none" ? "Sin categoría" : toolTypes[id];
  let scoped = $derived((snapshot.data?.entries ?? []).filter(entry => entry.scope === scope));
  let detail = $derived(scoped.find(entry => entry.id === detailId));
  let usage = $derived(new Map((stats?.tools ?? []).map(row => [row.tool_id, row])));
  let detailUsage = $derived(usage.get(detailId));
  let external = $derived(detail?.template ? templateDestination(detail.template, value) : "");
  let visible = $derived.by(() => {
    const search = fold(filters.query.trim());
    return scoped.filter(entry => {
      if (!filters.showAll && (entry.hidden || entry.status === "broken")) return false;
      if (filters.favorite && !entry.favorite) return false;
      if (filters.cost !== "all" && filters.cost !== (entry.cost ?? "unknown")) return false;
      if (filters.status !== "all" && filters.status !== (entry.status ?? "unknown")) return false;
      if (filters.integration !== "all" && filters.integration !== entry.integration) return false;
      if (filters.spain !== "all" && filters.spain !== (entry.spain_available === null ? "unknown" : String(entry.spain_available))) return false;
      if (filters.input !== "all" && !entry.input_types.some(type => type === filters.input)) return false;
      return !search || fold([entry.name, ...entry.aliases, entry.description, entry.notes, ...entry.input_types.map(type => toolTypes[type])].join(" ")).includes(search);
    }).sort((a, b) => {
      const aUsage = usage.get(a.id), bUsage = usage.get(b.id);
      const criteria = filters.sort === "cost" ? (a.cost ? costOrder[a.cost] : 3) - (b.cost ? costOrder[b.cost] : 3)
        : filters.sort === "usage" ? (bUsage?.validated_evidence ?? 0) - (aUsage?.validated_evidence ?? 0)
          || (bUsage?.active_evidence ?? 0) - (aUsage?.active_evidence ?? 0) : 0;
      return criteria || collator.compare(a.name, b.name) || a.id.localeCompare(b.id);
    });
  });
  let groups = $derived.by(() => {
    const byCategory = new Map<string, Entry[]>();
    for (const entry of visible) {
      // With a category filter, only that category's group is shown, not the entries' other categories.
      const ids = filters.input !== "all" ? [filters.input] : entry.input_types.length ? entry.input_types : ["none"];
      for (const id of ids) {
        if (!byCategory.has(id)) byCategory.set(id, []);
        byCategory.get(id)?.push(entry);
      }
    }
    return byCategory;
  });

  $effect(() => {
    const currentScope = scope;
    filters = { ...remembered[currentScope] };
    collapsed = [...folded[currentScope]];
    selected = [];
    selection = false;
    editorOpen = false;
    consentOpen = false;
    syncHash();
    void reload();
    void loadStats(currentScope);
  });

  async function reload() {
    const seq = ++loaded;
    try {
      const result = await request<Snapshot<Catalog>>(`${knowledgeApi}/catalog`);
      if (seq === loaded) { snapshot = result; loadError = ""; }
    } catch (error) {
      if (seq === loaded) loadError = errorText(error);
    }
  }

  async function loadStats(currentScope = scope) {
    const seq = ++statsLoaded;
    try {
      const result = await request<Statistics>(`/api/statistics?scope=${currentScope}`);
      if (seq === statsLoaded) { stats = result; statsError = ""; }
    } catch (error) {
      if (seq === statsLoaded) { stats = null; statsError = errorText(error); }
    }
  }

  function syncHash() {
    if (location.hash.split("?")[0] !== "#/herramientas") return;
    detailId = param(location.hash, "tool") ?? "";
    detailOpen = Boolean(detailId);
  }

  function detailClosed() {
    if (location.hash.split("?")[0] === "#/herramientas" && param(location.hash, "tool")) {
      history.replaceState(null, "", "#/herramientas");
    }
    detailId = "";
  }

  function remember() {
    queueMicrotask(() => { remembered[scope] = $state.snapshot(filters); });
  }
  function toggle(category: string) {
    if (folded[scope].has(category)) folded[scope].delete(category);
    else folded[scope].add(category);
    collapsed = [...folded[scope]];
  }

  function openEditor(kind: typeof editor, record?: Entry) {
    editor = kind;
    editorId = record?.id ?? "";
    editorRev = snapshot.revision;
    seed = record ? toolFields(record) : blankTool();
    recordName = record?.name ?? "";
    problem = "";
    editorOpen = true;
  }

  async function mutate(path: string, method: string, body: Record<string, unknown>, version = snapshot.revision) {
    if (busy) return false;
    const startedScope = scope;
    busy = true;
    problem = "";
    saved = "";
    try {
      snapshot = await request<Snapshot<Catalog>>(`${knowledgeApi}/catalog/${startedScope}/${path}`, json({ ...body, revision: version }, method));
      if (scope === startedScope) saved = "Catálogo actualizado.";
      return true;
    } catch (error) {
      problem = errorText(error);
      return false;
    } finally { busy = false; }
  }

  async function saveTool(changes: Partial<ToolFields>) {
    const target = editor === "bulk" ? "entries/bulk" : editor === "edit" ? `entries/${editorId}` : "entries";
    if (await mutate(target, editor === "edit" ? "PATCH" : "POST", { changes, ...(editor === "bulk" ? { ids: selected } : {}) }, editorRev)) {
      if (editor === "bulk") { selection = false; selected = []; }
      editorOpen = false;
    }
  }

  async function submitAction(event: SubmitEvent) {
    event.preventDefault();
    let result = false;
    if (editor === "copy") result = await mutate(`entries/${editorId}/copy`, "POST", {}, editorRev);
    else if (editor === "delete-tool") result = await mutate(`entries/${editorId}`, "DELETE", { confirm: true }, editorRev);
    else if (editor === "reset") {
      busy = true;
      problem = "";
      try {
        await request("/api/statistics/reset", json({ confirm: true }, "POST"));
        await loadStats();
        saved = "Punto de corte actualizado; el historial no cambió.";
        result = true;
      } catch (error) { problem = errorText(error); }
      finally { busy = false; }
    }
    if (!result) return;
    editorOpen = false;
    if (editor === "delete-tool" && detailId === editorId) detailOpen = false;
  }

  async function acceptNewRevision() {
    await reload();
    if (snapshot.error || loadError) return;
    editorRev = snapshot.revision;
    problem = "Revisión recargada. Comprueba los campos antes de volver a guardar.";
  }

  function openConsent() {
    value = "";
    authorized = false;
    consentOpen = true;
  }

  function launch() {
    if (!authorized || !external) return;
    window.open(external, "_blank", "noopener,noreferrer");
    consentOpen = false;
    authorized = false;
    value = "";
  }
</script>

<svelte:window onhashchange={syncHash} />

<div class="title">
  <div><div class="eyebrow">Recursos · {scopeNames[scope]}</div><h1>Herramientas</h1><p>Catálogo por dato de partida · configuración independiente por ámbito.</p></div>
  <div class="actions">
    <button class="primary" onclick={() => openEditor("new")} disabled={!writable}>＋ Añadir herramienta</button>
  </div>
</div>

{#if snapshot.error || loadError}<p class="error-state" role="alert">{snapshot.error ?? loadError}{snapshot.data ? " · Solo lectura" : ""} <button onclick={reload}>Recargar catálogo</button></p>{/if}
{#if saved}<p role="status">{saved}</p>{/if}
{#if problem && !editorOpen}<p role="alert">{problem} <button onclick={reload}>Recargar catálogo</button></p>{/if}
{#if !snapshot.data && !loadError && !snapshot.error}<p class="loading">Cargando catálogo…</p>{/if}
{#if snapshot.data}
  <div class="catalog-toolbar">
    <div class="catalog-query">
      <label class="toolbar-field search">Buscar<input bind:value={filters.query} oninput={remember} placeholder="Buscar herramienta, alias, categoría…" /></label>
      <label class="toolbar-field">Coste<select bind:value={filters.cost} onchange={remember}><option value="all">Todos los costes</option><option value="unknown">-</option>{#each Object.entries(costs) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="toolbar-field">Estado<select bind:value={filters.status} onchange={remember}><option value="all">Todos los estados</option><option value="unknown">-</option>{#each Object.entries(statuses) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="toolbar-field">Ordenar por<select bind:value={filters.sort} onchange={remember}><option value="name">Nombre</option><option value="cost">Coste</option><option value="usage">Uso</option></select></label>
      <label class="toolbar-field">Integración<select bind:value={filters.integration} onchange={remember}><option value="all">Todas</option>{#each Object.entries(integrations) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="toolbar-field">Desde España<select bind:value={filters.spain} onchange={remember}><option value="all">Todas</option><option value="true">Sí</option><option value="false">No</option><option value="unknown">-</option></select></label>
      <label class="toolbar-field">Categoría<select bind:value={filters.input} onchange={remember}><option value="all">Todas</option>{#each Object.entries(toolTypes) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
    </div>
    <div class="catalog-actions">
      <div class="catalog-toggles">
        <label><input type="checkbox" bind:checked={filters.favorite} onchange={remember} /> Favoritas</label>
        <label><input type="checkbox" bind:checked={filters.showAll} onchange={remember} /> Mostrar ocultas y no funcionales</label>
        <button class="ghost" onclick={() => { filters = defaults(); remember(); }}>Limpiar filtros</button>
      </div>
      <div class="catalog-toggles">
        <span class="small">{visible.length} / {scoped.length} herramientas</span>
        {#if selection}<button disabled={!writable || !selected.length} onclick={() => openEditor("bulk")}>Editar selección ({selected.length})</button>{/if}
        <button aria-pressed={selection} onclick={() => { selection = !selection; if (!selection) selected = []; }}>{selection ? "Cancelar selección" : "Seleccionar / editar varias"}</button>
      </div>
    </div>
  </div>
  {#if filters.sort === "usage"}<p class="hint">Uso global: evidencias validadas, luego activas; desempate por nombre e ID.{stats?.cutoff ? ` Desde ${new Date(stats.cutoff).toLocaleString("es-ES")}.` : ""} {statsError}</p>{/if}
  {#if !visible.length}<p class="empty">No hay herramientas que coincidan. Las ocultas y no funcionales aparecen con «Mostrar ocultas y no funcionales».</p>{/if}
  <div class="box catalog-list">
    {#each groupIds as groupId (groupId)}
      {@const items = groups.get(groupId) ?? []}
      {#if items.length}
        <details class="cataloggroup" open={!collapsed.includes(groupId)} ontoggle={(event) => { if ((event.currentTarget as HTMLDetailsElement).open === collapsed.includes(groupId)) toggle(groupId); }}>
          <summary><span>{groupName(groupId)} · {items.length}</span></summary>
          {#each items as item (item.id)}
            {@const metric = usage.get(item.id)}
            <div class="catalogrow" class:muted-row={item.hidden || item.status === "broken"}>
              <div>
                {#if selection}<input type="checkbox" aria-label={`Seleccionar ${item.name}`} value={item.id} bind:group={selected} />{/if}
                <a class="tool-link" href={withParam("#/herramientas", "tool", item.id)}>{item.name}</a>
                {#if item.url}<a class="official" href={item.url} target="_blank" rel="noopener noreferrer" title={`Sitio oficial de ${item.name}`} aria-label={`Sitio oficial de ${item.name}`}>↗</a>{/if}
                <div class="small">{item.description || "-"}</div>
              </div>
              <span class="badge" class:accent={item.integration === "internal"}>{integrations[item.integration]}</span>
              <span class="small state">{item.status ? statuses[item.status] : "Estado -"} · {item.cost ? costs[item.cost] : "Coste -"}{item.hidden ? " · Oculta" : ""} · {metric?.active_evidence ?? 0} evidencias</span>
              <div class="row-actions">
                <button class="fav" aria-pressed={item.favorite} title={item.favorite ? "Quitar de favoritas" : "Marcar favorita"} aria-label={`${item.favorite ? "Quitar de favoritas" : "Marcar favorita"}: ${item.name}`} disabled={!writable} onclick={() => mutate(`entries/${item.id}`, "PATCH", { changes: { favorite: !item.favorite } })}>{item.favorite ? "★" : "☆"}</button>
                <button disabled={!writable} onclick={() => mutate(`entries/${item.id}`, "PATCH", { changes: { hidden: !item.hidden } })}>{item.hidden ? "Restaurar" : "Ocultar"}</button>
                <button disabled={!writable} onclick={() => openEditor("edit", item)}>Editar</button>
                <button class="danger" disabled={!writable} onclick={() => openEditor("delete-tool", item)}>Borrar</button>
              </div>
            </div>
          {/each}
        </details>
      {/if}
    {/each}
  </div>
  <details class="box stats-panel">
    <summary>Estadísticas de herramientas</summary>
    <p>Uso global por procedencia: evidencias distintas, informes que citan la herramienta y ejecuciones reales. No se cuentan clics.</p>
    {#if statsError}<p role="alert">{statsError}</p>{/if}
    <p class="small">{stats?.cutoff ? `Desde ${new Date(stats.cutoff).toLocaleString("es-ES")}` : "Sin punto de corte"}</p>
    <button onclick={() => openEditor("reset")} disabled={!stats || busy}>Reiniciar estadísticas operativas</button>
  </details>
{/if}

<Modal bind:open={detailOpen} title={detail?.name ?? "Ficha de herramienta"} eyebrow={detail?.id ?? scopeNames[scope]} onclose={detailClosed} wide>
  {#if detail}
    <div class="actions"><span class="badge">{integrations[detail.integration]}</span><span class="badge">{detail.cost ? costs[detail.cost] : "-"}</span><span class="badge" class:bad={detail.status === "broken"}>{detail.status ? statuses[detail.status] : "-"}</span>{#if detail.hidden}<span class="badge warn">Oculta</span>{/if}{#if detail.favorite}<span class="badge accent">Favorita</span>{/if}</div>
    {#if detail.description}<p>{detail.description}</p>{/if}
    {#if detail.aliases.length}<p class="small">Alias: {detail.aliases.join(" · ")}</p>{/if}
    {#if detail.url}<p><a href={detail.url} target="_blank" rel="noopener noreferrer">{detail.url} ↗</a></p>{:else}<p class="small">Enlace oficial: - {detail.url_note}</p>{/if}
    {#if detail.template}<button onclick={openConsent}>Preparar apertura con dato</button>{/if}
    {#if detail.integration === "internal"}
      <p class="small">Adaptador: {detail.adapter_id}. Para revisar disponibilidad y autorización, usa Investigar.</p>
      {#each detail.input_types.filter((type): type is InputType => type !== "utility") as type (type)}<a class="query" href={withParam("#/investigar", "type", type)}>Investigar: {types[type]}</a>{" "}{/each}
    {/if}
    <dl class="facts">
      <div><dt>Acceso geográfico</dt><dd>{detail.geography ? geographies[detail.geography] : "-"}</dd></div>
      <div><dt>Desde España</dt><dd>{yesNo(detail.spain_available)}</dd></div>
      <div><dt>Cuenta</dt><dd>{yesNo(detail.account_required)}</dd></div>
      <div><dt>Clave API</dt><dd>{yesNo(detail.api_key_required)}</dd></div>
      <div><dt>Suscripción</dt><dd>{yesNo(detail.subscription_required)}</dd></div>
    </dl>
    <details><summary>Instrucciones, verificación y notas</summary>
      {#if detail.instructions}<p class="text-block">{detail.instructions}</p>{/if}
      <p class="small">Última verificación: {detail.verified_on ?? "-"} · {detail.verification_kind === "own" ? "Propia" : detail.verification_kind === "documented" ? "Documental" : "-"}</p>
      <p class="text-block">{detail.verification_note || "-"}</p>
      {#if detail.notes}<p class="text-block">{detail.notes}</p>{/if}
    </details>
    {#if stats}
      <p class="small">Uso global: {detailUsage?.validated_evidence ?? 0} evidencias validadas de {detailUsage?.active_evidence ?? 0} activas · {detailUsage?.reports ?? 0} informes · {detailUsage?.executions ?? 0} ejecuciones</p>
    {/if}
    <div class="actions">
      <button class="primary" disabled={!writable} onclick={() => openEditor("edit", detail)}>Editar ficha</button>
      <button disabled={!writable} onclick={() => openEditor("copy", detail)}>Copiar a {scopeNames[scope === "people" ? "companies" : "people"]}</button>
      <button disabled={!writable} onclick={() => mutate(`entries/${detail?.id}`, "PATCH", { changes: { hidden: !detail?.hidden } })}>{detail.hidden ? "Restaurar" : "Ocultar"}</button>
      <button class="danger" disabled={!writable} onclick={() => openEditor("delete-tool", detail)}>Borrar definitivamente</button>
    </div>
    {#if detail.status === "broken"}<p class="hint">No funcional. Restaurar la visibilidad no cambia el estado.</p>{/if}
    {#if problem && !editorOpen}<p role="alert">{problem} <button onclick={reload}>Recargar catálogo</button></p>{/if}
  {:else if snapshot.data}<p class="empty">Esta herramienta no está disponible en {scopeNames[scope]}.</p>
  {:else}<p>{snapshot.error ?? loadError ?? "Cargando catálogo…"}</p>{/if}
</Modal>

<Modal bind:open={consentOpen} title="Abrir consulta externa" eyebrow="Autorización explícita" onclose={() => { value = ""; authorized = false; }}>
  {#if detail?.template}
    <p>{detail.name} recibirá el dato únicamente al abrir su sitio. No se añade al catálogo{caseId ? " ni al expediente" : ""}.</p>
    <p class="small">Tipo: {types[detail.template.input_type]}</p>
    <label class="field"><span>Dato autorizado</span><input bind:value autocomplete="off" maxlength="2000" oninput={() => { authorized = false; }} /></label>
    {#if external}<p>Destino: <code>{external}</code></p>{/if}
    <label class="inline"><input type="checkbox" bind:checked={authorized} disabled={!external} /> Autorizo enviar este dato al sitio indicado</label>
    <div class="actions"><button class="primary" disabled={!authorized || !external} onclick={launch}>Abrir sitio externo</button><button onclick={() => { consentOpen = false; }}>Cancelar</button></div>
  {/if}
</Modal>

<Modal bind:open={editorOpen} title={editor === "new" ? "Añadir herramienta" : editor === "edit" ? "Editar ficha" : editor === "bulk" ? "Editar selección" : editor === "copy" ? "Copiar ficha" : editor === "reset" ? "Reiniciar estadísticas" : "Borrar herramienta"} eyebrow={scopeNames[scope]} wide={editor === "new" || editor === "edit" || editor === "bulk"}>
  {#if problem}<p role="alert">{problem}</p>{#if editor !== "reset"}<button onclick={acceptNewRevision}>Recargar revisión conservando la edición</button>{/if}{/if}
  {#if editorOpen}
    {#if editor === "new" || editor === "edit" || editor === "bulk"}
      <KnowledgeToolForm initial={seed} busy={busy || !!snapshot.error} bulk={editor === "bulk"} changesOnly={editor === "edit"} onsave={saveTool} />
    {:else}
      <form onsubmit={submitAction}>
        {#if editor === "copy"}<p>La ficha se copia con un nuevo ID. Los cambios posteriores serán independientes.</p>{/if}
        {#if editor === "delete-tool"}<p>Se eliminará «{recordName}» del catálogo actual. Referencias históricas en expedientes, informes y metodología se conservan.</p>{/if}
        {#if editor === "reset"}<p>Se fija un nuevo punto de corte local para ambos ámbitos. No se borran evidencias, informes ni ejecuciones anteriores.</p>{/if}
        <div class="actions"><button class={editor === "delete-tool" || editor === "reset" ? "danger" : "primary"} disabled={busy || (editor !== "reset" && !!snapshot.error)}>{editor === "copy" ? "Confirmar copia" : "Confirmar"}</button><button type="button" onclick={() => { editorOpen = false; }}>Cancelar</button></div>
      </form>
    {/if}
  {/if}
</Modal>

<style>
  .catalog-toolbar { background: #111925; border: 1px solid #3c4c62; border-radius: var(--radius); padding: 18px 20px 14px; margin-bottom: 22px; }
  .catalog-query { display: grid; grid-template-columns: minmax(220px, 2fr) repeat(3, minmax(150px, 1fr)); gap: 14px 16px; }
  .catalog-query .search { grid-row: span 1; }
  .toolbar-field { display: flex; flex-direction: column; gap: 6px; font: 650 12px/1.4 var(--sans); color: #c1cde0; }
  .toolbar-field input, .toolbar-field select { margin: 0; min-height: var(--control-h); font: 400 14px/1.4 var(--sans); }
  .catalog-actions { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px 18px; border-top: 1px solid var(--line); margin-top: 16px; padding-top: 14px; }
  .catalog-toggles { display: flex; flex-wrap: wrap; align-items: center; gap: 12px 18px; }
  .catalog-toggles label { display: inline-flex; align-items: center; gap: 8px; color: #c1cde0; }
  .catalog-actions button { min-height: 38px; }
  .catalog-list { padding: 22px 24px; }
  .cataloggroup { margin: 0 0 20px; }
  .cataloggroup:last-child { margin-bottom: 0; }
  .cataloggroup summary { display: flex; justify-content: space-between; align-items: center; gap: 12px; cursor: pointer; padding: 10px 14px; background: #48e9f209; border-left: 3px solid var(--b); color: var(--b); font: 700 13px/1.4 var(--mono); letter-spacing: .2px; list-style: none; }
  .cataloggroup summary::before { content: "▶"; margin-right: 8px; font-size: 10px; transition: transform .15s; }
  .cataloggroup[open] summary::before { transform: rotate(90deg); }
  .cataloggroup summary > span:first-child { flex: 1; }
  .catalogrow { display: grid; grid-template-columns: minmax(200px, 1fr) minmax(80px, auto) minmax(160px, 230px) auto; align-items: center; gap: 12px 16px; padding: 14px 4px; border-bottom: 1px solid var(--line); min-width: 0; }
  .catalogrow > div:first-child { min-width: 0; overflow-wrap: anywhere; }
  .catalogrow .small { margin-top: 3px; }
  .muted-row { opacity: .72; }
  .tool-link { color: var(--b); font-weight: 700; font-size: 14px; text-decoration: none; }
  .tool-link:hover { color: var(--a); text-decoration: underline; }
  .official { margin-left: 6px; text-decoration: none; }
  .state { justify-self: start; }
  .row-actions { display: flex; justify-content: flex-end; gap: 6px; }
  .row-actions button { min-height: 34px; padding: 7px 11px; font-size: 12px; }
  .row-actions .fav { color: var(--a); font-size: 17px; line-height: 1; min-width: 36px; }
  .stats-panel summary { cursor: pointer; color: var(--b); font-weight: 700; }
  .facts { display: flex; flex-wrap: wrap; gap: var(--space-3); margin-top: var(--space-3); }
  .text-block { white-space: pre-wrap; overflow-wrap: anywhere; }
  p code, p a { overflow-wrap: anywhere; }
  @media (max-width: 1250px) { .catalogrow { grid-template-columns: minmax(0, 1fr) auto; } .catalogrow .state { grid-column: 1; } .row-actions { grid-column: 2; grid-row: 1 / span 2; flex-wrap: wrap; } .catalog-query { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
