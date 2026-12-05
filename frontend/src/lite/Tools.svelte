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
    templateDestination, toolFields, types, withParam, yesNo, type Catalog, type Category, type Entry, type Snapshot,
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
  let editor = $state<"new" | "edit" | "bulk" | "category" | "copy" | "delete-tool" | "delete-category" | "reset">("new");
  let editorRev = $state<string | null>(null);
  let editorId = $state("");
  let seed = $state<ToolFields>(blankTool());
  let categoryName = $state("");
  let targetCategory = $state("");
  let loaded = 0;
  let statsLoaded = 0;
  const collator = new Intl.Collator("es", { numeric: true, sensitivity: "base" });
  const costOrder = { free: 0, freemium: 1, paid: 2 };
  let writable = $derived(!!snapshot.data && !snapshot.error && !busy);
  let categories = $derived((snapshot.data?.categories ?? []).filter(category => category.scope === scope).sort((a, b) => collator.compare(a.name, b.name)));
  let scoped = $derived((snapshot.data?.entries ?? []).filter(entry => entry.scope === scope));
  let copyTargets = $derived((snapshot.data?.categories ?? []).filter(category => category.scope !== scope).sort((a, b) => collator.compare(a.name, b.name)));
  let detail = $derived(scoped.find(entry => entry.id === detailId));
  let usage = $derived(new Map((stats?.tools ?? []).map(row => [row.tool_id, row])));
  let detailUsage = $derived(usage.get(detailId));
  let external = $derived(detail?.template ? templateDestination(detail.template, value) : "");
  let visible = $derived.by(() => {
    const search = fold(filters.query.trim());
    const names = new Map(categories.map(category => [category.id, category.name]));
    return scoped.filter(entry => {
      if (!filters.showAll && (entry.hidden || entry.status === "broken")) return false;
      if (filters.favorite && !entry.favorite) return false;
      if (filters.cost !== "all" && filters.cost !== (entry.cost ?? "unknown")) return false;
      if (filters.status !== "all" && filters.status !== (entry.status ?? "unknown")) return false;
      if (filters.integration !== "all" && filters.integration !== entry.integration) return false;
      if (filters.spain !== "all" && filters.spain !== (entry.spain_available === null ? "unknown" : String(entry.spain_available))) return false;
      if (filters.input !== "all" && !entry.input_types.some(type => type === filters.input)) return false;
      return !search || fold([entry.name, ...entry.aliases, entry.description, entry.notes, names.get(entry.category_id)].join(" ")).includes(search);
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
      if (!byCategory.has(entry.category_id)) byCategory.set(entry.category_id, []);
      byCategory.get(entry.category_id)?.push(entry);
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

  function openEditor(kind: typeof editor, record?: Entry | Category) {
    editor = kind;
    editorId = record?.id ?? "";
    editorRev = snapshot.revision;
    seed = record && "favorite" in record ? toolFields(record) : blankTool(categories[0]?.id);
    categoryName = record?.name ?? "";
    targetCategory = "";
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
    if (editor === "category") result = await mutate(`categories${editorId ? `/${editorId}` : ""}`, editorId ? "PATCH" : "POST", { name: categoryName }, editorRev);
    else if (editor === "copy") result = await mutate(`entries/${editorId}/copy`, "POST", { category_id: targetCategory }, editorRev);
    else if (editor === "delete-category") result = await mutate(`categories/${editorId}`, "DELETE", { confirm: true, reassign_to: targetCategory || null }, editorRev);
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
    <button onclick={() => openEditor("category")} disabled={!writable}>Nueva categoría</button>
    <button class="primary" onclick={() => openEditor("new")} disabled={!writable || !categories.length}>＋ Añadir herramienta</button>
  </div>
</div>

{#if snapshot.error || loadError}<p class="error-state" role="alert">{snapshot.error ?? loadError}{snapshot.data ? " · Solo lectura" : ""} <button onclick={reload}>Recargar catálogo</button></p>{/if}
{#if saved}<p role="status">{saved}</p>{/if}
{#if problem && !editorOpen}<p role="alert">{problem} <button onclick={reload}>Recargar catálogo</button></p>{/if}
{#if !snapshot.data && !loadError && !snapshot.error}<p class="loading">Cargando catálogo…</p>{/if}
{#if snapshot.data}
  <div class="box toolbar">
    <div class="filters">
      <label class="field"><span>Buscar</span><input bind:value={filters.query} oninput={remember} placeholder="Herramienta, alias, categoría…" /></label>
      <label class="field"><span>Coste</span><select bind:value={filters.cost} onchange={remember}><option value="all">Todos</option><option value="unknown">-</option>{#each Object.entries(costs) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="field"><span>Estado</span><select bind:value={filters.status} onchange={remember}><option value="all">Todos</option><option value="unknown">-</option>{#each Object.entries(statuses) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="field"><span>Integración</span><select bind:value={filters.integration} onchange={remember}><option value="all">Todas</option>{#each Object.entries(integrations) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="field"><span>Desde España</span><select bind:value={filters.spain} onchange={remember}><option value="all">Todas</option><option value="true">Sí</option><option value="false">No</option><option value="unknown">-</option></select></label>
      <label class="field"><span>Dato de partida</span><select bind:value={filters.input} onchange={remember}><option value="all">Todos</option>{#each Object.entries(types) as [id, label] (id)}<option value={id}>{label}</option>{/each}</select></label>
      <label class="field"><span>Ordenar por</span><select bind:value={filters.sort} onchange={remember}><option value="name">Nombre</option><option value="cost">Coste</option><option value="usage">Uso</option></select></label>
    </div>
    <div class="actions">
      <label class="inline"><input type="checkbox" bind:checked={filters.favorite} onchange={remember} /> Favoritas</label>
      <label class="inline"><input type="checkbox" bind:checked={filters.showAll} onchange={remember} /> Mostrar todas</label>
      <button onclick={() => { filters = defaults(); remember(); }}>Limpiar filtros</button>
      <button aria-pressed={selection} onclick={() => { selection = !selection; if (!selection) selected = []; }}>Seleccionar / editar varias</button>
      {#if selection}<button disabled={!writable || !selected.length} onclick={() => openEditor("bulk")}>Editar selección ({selected.length})</button>{/if}
      <span class="small">{visible.length} de {scoped.length} fichas</span>
    </div>
  </div>
  {#if filters.sort === "usage"}<p class="hint">Uso global: evidencias validadas, luego activas; desempate por nombre e ID.{stats?.cutoff ? ` Desde ${new Date(stats.cutoff).toLocaleString("es-ES")}.` : ""} {statsError}</p>{/if}
  {#if !visible.length}<p class="empty">No hay fichas que coincidan. Las ocultas y no funcionales se muestran con «Mostrar todas».</p>{/if}
  {#each categories as category (category.id)}
    {@const items = groups.get(category.id) ?? []}
    {#if items.length || !filters.query.trim() && !scoped.some(entry => entry.category_id === category.id)}
      <section class="box category">
        <div class="sectionhead">
          <h2><button class="query" aria-expanded={!collapsed.includes(category.id)} onclick={() => toggle(category.id)}>{collapsed.includes(category.id) ? "▸" : "▾"} {category.name} <span class="small">({items.length})</span></button></h2>
          <div class="actions"><button disabled={!writable} onclick={() => openEditor("category", category)}>Renombrar</button><button disabled={!writable} onclick={() => openEditor("delete-category", category)}>Eliminar categoría</button></div>
        </div>
        {#if !collapsed.includes(category.id)}
          {#each items as item (item.id)}
            {@const metric = usage.get(item.id)}
            <div class="tool-row">
              {#if selection}<label class="inline"><input type="checkbox" aria-label={`Seleccionar ${item.name}`} value={item.id} bind:group={selected} /></label>{/if}
              <div class="tool-name">
                <a class="query" href={withParam("#/herramientas", "tool", item.id)}>{item.name}</a>
                {#if item.url}<a href={item.url} target="_blank" rel="noopener noreferrer" aria-label={`Sitio oficial de ${item.name}`}>↗</a>{/if}
              </div>
              <div class="badges"><span class="badge">{item.cost ? costs[item.cost] : "-"}</span><span class="badge" class:bad={item.status === "broken"} class:ok={item.status === "working"}>{item.status ? statuses[item.status] : "-"}</span><span class="badge">{integrations[item.integration]}</span>{#if item.hidden}<span class="badge warn">Oculta</span>{/if}</div>
              {#if filters.sort === "usage"}<span class="small">{metric?.validated_evidence ?? 0} validadas · {metric?.active_evidence ?? 0} activas</span>{/if}
              <div class="actions"><button class="query" aria-pressed={item.favorite} aria-label={`${item.favorite ? "Quitar de favoritas" : "Marcar favorita"}: ${item.name}`} disabled={!writable} onclick={() => mutate(`entries/${item.id}`, "PATCH", { changes: { favorite: !item.favorite } })}>{item.favorite ? "★" : "☆"}</button></div>
            </div>
          {:else}<p class="muted">Sin herramientas en esta categoría.</p>{/each}
        {/if}
      </section>
    {/if}
  {/each}
  <details class="box category">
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
      {#each detail.input_types as type (type)}<a class="query" href={withParam("#/investigar", "type", type)}>Investigar: {types[type]}</a>{" "}{/each}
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
      <button disabled={!writable || !copyTargets.length} onclick={() => openEditor("copy", detail)}>Copiar a {scopeNames[scope === "people" ? "companies" : "people"]}</button>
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

<Modal bind:open={editorOpen} title={editor === "new" ? "Añadir herramienta" : editor === "edit" ? "Editar ficha" : editor === "bulk" ? "Editar selección" : editor === "category" ? editorId ? "Renombrar categoría" : "Nueva categoría" : editor === "copy" ? "Copiar ficha" : editor === "delete-category" ? "Eliminar categoría" : editor === "reset" ? "Reiniciar estadísticas" : "Borrar herramienta"} eyebrow={scopeNames[scope]} wide={editor === "new" || editor === "edit" || editor === "bulk"}>
  {#if problem}<p role="alert">{problem}</p>{#if editor !== "reset"}<button onclick={acceptNewRevision}>Recargar revisión conservando la edición</button>{/if}{/if}
  {#if editorOpen}
    {#if editor === "new" || editor === "edit" || editor === "bulk"}
      <KnowledgeToolForm initial={seed} {categories} busy={busy || !!snapshot.error} bulk={editor === "bulk"} changesOnly={editor === "edit"} onsave={saveTool} />
    {:else}
      <form onsubmit={submitAction}>
        {#if editor === "category"}<label class="field"><span>Nombre de categoría</span><input bind:value={categoryName} maxlength="250" required /></label>{/if}
        {#if editor === "copy"}<p>La ficha se copia con un nuevo ID. Los cambios posteriores serán independientes.</p>{/if}
        {#if editor === "delete-category"}<p>Se eliminará «{categoryName}». Sus fichas se conservan; selecciona su nuevo destino si tiene herramientas.</p>{/if}
        {#if editor === "delete-tool"}<p>Se eliminará «{categoryName}» del catálogo actual. Referencias históricas en expedientes, informes y metodología se conservan.</p>{/if}
        {#if editor === "reset"}<p>Se fija un nuevo punto de corte local para ambos ámbitos. No se borran evidencias, informes ni ejecuciones anteriores.</p>{/if}
        {#if editor === "copy" || editor === "delete-category" && scoped.some(entry => entry.category_id === editorId)}
          <label class="field"><span>Categoría de destino</span><select bind:value={targetCategory} required>
            <option value="" disabled>Selecciona explícitamente el destino</option>
            {#each (editor === "copy" ? copyTargets : categories.filter(category => category.id !== editorId)) as category (category.id)}<option value={category.id}>{category.name}</option>{/each}
          </select></label>
        {/if}
        <div class="actions"><button class={editor === "delete-category" || editor === "delete-tool" || editor === "reset" ? "danger" : "primary"} disabled={busy || (editor !== "reset" && !!snapshot.error)}>{editor === "category" ? "Guardar categoría" : editor === "copy" ? "Confirmar copia" : "Confirmar"}</button><button type="button" onclick={() => { editorOpen = false; }}>Cancelar</button></div>
      </form>
    {/if}
  {/if}
</Modal>

<style>
  .toolbar { position: sticky; top: 0; z-index: 1; }
  .filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 8rem), 1fr)); gap: var(--space-3); }
  .toolbar .actions, .category, .facts, .actions { margin-top: var(--space-3); }
  .sectionhead h2 { min-width: 0; }
  .sectionhead h2 button { text-align: left; white-space: normal; }
  .tool-row { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); padding: var(--space-2) 0; border-top: 1px solid var(--line); }
  .tool-row > .actions, .sectionhead > .actions { margin: 0; margin-left: auto; }
  .tool-name { flex: 1 1 16rem; min-width: 0; overflow-wrap: anywhere; }
  .tool-name a { margin-inline-end: var(--space-2); }
  .badges { display: flex; flex-wrap: wrap; gap: var(--space-2); }
  .facts { display: flex; flex-wrap: wrap; gap: var(--space-3); }
  .text-block { white-space: pre-wrap; overflow-wrap: anywhere; }
  p code, p a { overflow-wrap: anywhere; }
</style>
