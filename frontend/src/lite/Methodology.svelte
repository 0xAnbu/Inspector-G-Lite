<script lang="ts">
  import { confirmAction } from "./confirm.svelte";
  import Modal from "../components/ui/Modal.svelte";
  import { json, request, type Scope } from "./api";
  import { errorText, knowledgeApi, param, scopeNames, types, withParam, type Catalog, type InputType, type Method,
    type Progress, type Route, type Snapshot, type Step } from "./knowledge";

  let { caseId, scope }: { caseId?: string; scope: Scope } = $props();
  let snapshot = $state<Snapshot<Method>>({ revision: null, data: null, error: null });
  let catalog = $state<Snapshot<Catalog>>({ revision: null, data: null, error: null });
  let progress = $state<Progress>({ routes: [] });
  let routeId = $state<string | null>(null);
  let busy = $state(false);
  let error = $state("");
  let notice = $state("");
  let reading = 0;
  let editorOpen = $state(false);
  let editor = $state<"route" | "guidance" | "delete">("route");
  let editorRev = $state<string | null>(null);
  let draft = $state<Omit<Route, "id"> & { id?: string }>({ scope: "people", title: "", input_types: [], guidance: null, steps: [] });
  let guidance = $state("");
  let formError = $state("");
  const emptyStep = (): Step => ({ title: "", objective: "", actions: "", tools: [], expected: "", next: "" });
  let writable = $derived(!!snapshot.data && !snapshot.error && !busy);
  let routes = $derived((snapshot.data?.routes ?? []).filter(route => route.scope === scope));
  let active = $derived(routes.find(route => route.id === routeId) ?? (routeId === null ? routes[0] : undefined));
  let done = $derived(new Set(progress.routes.find(route => route.id === active?.id)?.completed ?? []));
  let scopedTools = $derived((catalog.data?.entries ?? []).filter(tool => tool.scope === scope).sort((a, b) => a.name.localeCompare(b.name, "es")));
  let linkedTools = $derived(new Map(scopedTools.map(tool => [tool.id, tool])));
  let currentGuidance = $derived(snapshot.data?.guidance[scope] ?? "");

  $effect(() => {
    const selectedCase = caseId;
    const selectedScope = scope;
    syncHash();
    void reload(selectedCase, selectedScope);
  });

  function syncHash() {
    if (location.hash.split("?")[0] === "#/metodologia") routeId = param(location.hash, "route");
  }

  async function reload(selectedCase = caseId, selectedScope = scope) {
    const seq = ++reading;
    error = "";
    const result = await Promise.allSettled([
      request<Snapshot<Method>>(`${knowledgeApi}/methodology`),
      request<Snapshot<Catalog>>(`${knowledgeApi}/catalog`),
      selectedCase ? request<Progress>(`${knowledgeApi}/progress/${encodeURIComponent(selectedCase)}/${selectedScope}`) : Promise.resolve({ routes: [] }),
    ] as const);
    if (seq !== reading) return;
    if (result[0].status === "fulfilled") snapshot = result[0].value;
    else error = errorText(result[0].reason);
    if (result[1].status === "fulfilled") catalog = result[1].value;
    else catalog = { revision: null, data: null, error: errorText(result[1].reason) };
    if (result[2].status === "fulfilled") progress = result[2].value;
    else { progress = { routes: [] }; error ||= errorText(result[2].reason); }
  }

  async function toggle(step: Step, completed: boolean) {
    if (!caseId || !active || !step.id || busy) return;
    const activeCase = caseId, activeScope = scope;
    error = "";
    busy = true;
    try {
      const result = await request<Progress>(`${knowledgeApi}/progress/${encodeURIComponent(caseId)}/${scope}/${active.id}/${step.id}`,
        json({ completed }, "PUT"));
      if (caseId === activeCase && scope === activeScope) progress = result;
    } catch (reason) { error = errorText(reason); }
    finally { busy = false; }
  }

  function edit(kind: typeof editor, route?: Route) {
    editor = kind;
    draft = route ? JSON.parse(JSON.stringify(route)) : { scope, title: "", input_types: [], guidance: null, steps: [] };
    guidance = currentGuidance;
    editorRev = snapshot.revision;
    formError = "";
    editorOpen = true;
  }

  function move(index: number, offset: number) {
    const adjusted = index + offset;
    if (adjusted < 0 || adjusted >= draft.steps.length) return;
    const steps = [...draft.steps];
    [steps[index], steps[adjusted]] = [steps[adjusted], steps[index]];
    draft.steps = steps;
  }

  function addReference(step: Step, select: HTMLSelectElement) {
    const tool = linkedTools.get(select.value);
    if (tool && !step.tools.some(ref => ref.id === tool.id)) step.tools.push({ id: tool.id, name: tool.name });
    select.value = "";
  }

  async function acceptNewRevision() {
    await reload();
    if (snapshot.error || error) return;
    editorRev = snapshot.revision;
    formError = "Revisión recargada. Comprueba los campos antes de volver a guardar.";
  }

  async function submit(event: SubmitEvent) {
    event.preventDefault();
    if (!editorRev || busy || draft.scope !== scope && editor !== "guidance") return;
    busy = true;
    formError = "";
    notice = "";
    try {
      const creating = editor === "route" && !draft.id;
      const route = editor === "guidance" ? "guidance" : `routes${draft.id ? `/${draft.id}` : ""}`;
      const payload = editor === "guidance" ? { guidance: guidance.trim() || null } : editor === "delete" ? { confirm: true }
        : { route: { ...$state.snapshot(draft), guidance: draft.guidance?.trim() || null } };
      const existing = new Set(routes.map(row => row.id));
      snapshot = await request<Snapshot<Method>>(`${knowledgeApi}/methodology/${scope}/${route}`, json({ ...payload, revision: editorRev },
        editor === "delete" ? "DELETE" : creating ? "POST" : "PUT"));
      if (creating) {
        const created = snapshot.data?.routes.find(row => row.scope === scope && !existing.has(row.id));
        if (created) location.hash = withParam("#/metodologia", "route", created.id);
      } else if (editor === "delete") location.hash = "#/metodologia";
      notice = "Metodología actualizada.";
      editorOpen = false;
      await reload();
    } catch (reason) { formError = errorText(reason); }
    finally { busy = false; }
  }

  const readable = (text: string) => text.replace(/\*\*(.+?)\*\*/g, "$1");
</script>

<svelte:window onhashchange={syncHash} />

<div class="title">
  <div><div class="eyebrow">Recursos · {scopeNames[scope]}</div><h1>Metodología</h1><p>Selecciona un dato de partida. Sigue los pasos en el orden que necesites.</p></div>
  <div class="actions"><button onclick={() => reload()}>Recargar metodología</button><button class="primary" disabled={!writable} onclick={() => edit("route")}>＋ Añadir ruta</button></div>
</div>
{#if snapshot.error || error}<p class="error-state" role="alert">{snapshot.error ?? error}{snapshot.error && snapshot.data ? " · Solo lectura" : ""}</p>{/if}
{#if notice}<p role="status">{notice}</p>{/if}
{#if !snapshot.data && !snapshot.error && !error}<p class="loading">Cargando metodología…</p>{/if}
{#if snapshot.data}
  <nav class="route-tabs" aria-label="Rutas metodológicas">
    {#each routes as route (route.id)}
      <a class="route-tab" href={withParam("#/metodologia", "route", route.id)} aria-current={active?.id === route.id ? "page" : undefined}>{route.title}</a>
    {:else}<p class="empty">Este ámbito aún no tiene rutas.</p>{/each}
  </nav>
  <details class="box block">
    <summary>Orientación general de {scopeNames[scope]}</summary>
    {#if currentGuidance}<p class="text-block">{readable(currentGuidance)}</p>{:else}<p class="small">Sin orientación general.</p>{/if}
    <button disabled={!writable} onclick={() => edit("guidance")}>Editar orientación general</button>
  </details>
{/if}
{#if active}
  <section class="box block">
    <div class="sectionhead">
      <h2>{active.title}</h2><div class="actions">
        <button disabled={!writable} onclick={() => edit("route", active)}>Editar ruta y pasos</button>
        <button class="danger" disabled={!writable} onclick={() => edit("delete", active)}>Eliminar ruta</button>
      </div>
    </div>
    {#if active.guidance}<p class="text-block">{readable(active.guidance)}</p>{/if}
    <div class="actions">
      {#each active.input_types as type (type)}<a class="ghost" href={withParam("#/investigar", "type", type)}>Investigar: {types[type]}</a>{/each}
      {#if caseId}<a class="ghost" href="#/evidencias?add=1">Añadir evidencia</a>{/if}
    </div>
    {#if caseId && active.steps.length}
      <label class="small progress">{done.size} de {active.steps.length} pasos completados <progress max={active.steps.length} value={done.size}></progress></label>
    {:else if !caseId}<p class="hint">Selecciona un expediente para guardar el progreso y añadir evidencias.</p>{/if}
    <div class="steps">
      {#each active.steps as step, index (step.id)}
        <article class="step">
          <span class="stepnum" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span>
          <div class="step-body">
          <div class="step-header"><h3><span class="sr-only">Paso {index + 1}: </span>{step.title}</h3>
            {#if caseId}<label class="inline"><input type="checkbox" checked={!!step.id && done.has(step.id)} disabled={!writable} onchange={(event) => {
              const checked = event.currentTarget.checked;
              event.currentTarget.checked = !!step.id && done.has(step.id);
              void toggle(step, checked);
            }} /> Completado</label>{/if}
          </div>
          {#if step.objective}<p><strong>Objetivo:</strong> {readable(step.objective)}</p>{/if}
          <p class="text-block"><strong>Acción:</strong> {readable(step.actions)}</p>
          {#if step.expected && step.expected !== step.actions}<p class="text-block"><strong>Resultado esperado:</strong> {readable(step.expected)}</p>{/if}
          {#if step.next && step.next !== step.actions}<p class="text-block"><strong>Orientación siguiente:</strong> {readable(step.next)}</p>{/if}
          {#if step.tools.length}
            <div class="actions"><span class="small">Herramientas:</span>
              {#each step.tools as tool (tool.id)}
                {#if linkedTools.has(tool.id)}<a class="query" href={withParam("#/herramientas", "tool", tool.id)}>{tool.name}</a>
                {:else}<span class="small">{tool.name} · no disponible en el catálogo</span>{/if}
              {/each}
            </div>
          {/if}
          </div>
        </article>
      {:else}<p class="empty">Sin pasos en esta ruta.</p>{/each}
    </div>
  </section>
{:else if routeId && snapshot.data}<p class="empty">La ruta solicitada no existe en {scopeNames[scope]}. Selecciona otra ruta del listado.</p>{/if}

<Modal bind:open={editorOpen} title={editor === "guidance" ? "Editar orientación general" : editor === "delete" ? "Eliminar ruta" : draft.id ? "Editar ruta y pasos" : "Añadir ruta"} eyebrow={scopeNames[scope]} wide={editor === "route"}>
  {#if formError}<p role="alert">{formError}</p><button onclick={acceptNewRevision}>Recargar revisión conservando la edición</button>{/if}
  <form onsubmit={submit}>
    {#if editor === "delete"}<p>¿Eliminar «{draft.title}» y sus pasos? También se eliminarán las marcas de progreso de esta ruta.</p>
    {:else if editor === "guidance"}<label class="field"><span>Orientación general</span><textarea bind:value={guidance} rows="9" maxlength="60000"></textarea></label>
    {:else}
      <label class="field"><span>Título de la ruta</span><input bind:value={draft.title} maxlength="250" required /></label>
      <label class="field"><span>Orientación de la ruta</span><textarea bind:value={draft.guidance} rows="3" maxlength="60000"></textarea></label>
      <fieldset><legend>Datos de partida</legend><div class="actions">
        {#each Object.entries(types) as [id, label] (id)}<label class="inline"><input type="checkbox" value={id as InputType} bind:group={draft.input_types} /> {label}</label>{/each}
      </div></fieldset>
      <div class="sectionhead block"><h3>Pasos</h3><button type="button" onclick={() => draft.steps.push(emptyStep())}>＋ Añadir paso</button></div>
      {#each draft.steps as step, index (step)}
        <fieldset class="block"><legend>Paso {index + 1}{step.title ? ` · ${step.title}` : ""}</legend>
          <div class="actions">
            <button type="button" disabled={index === 0} onclick={() => move(index, -1)} aria-label={`Subir paso ${index + 1}`}>↑ Subir</button>
            <button type="button" disabled={index === draft.steps.length - 1} onclick={() => move(index, 1)} aria-label={`Bajar paso ${index + 1}`}>↓ Bajar</button>
            <button type="button" class="danger" onclick={async () => { if (!step.id || await confirmAction("¿Eliminar el paso y su progreso al guardar la ruta?")) draft.steps.splice(index, 1); }}>Quitar paso</button>
          </div>
          <label class="field"><span>Título del paso</span><input bind:value={step.title} maxlength="250" required /></label>
          <label class="field"><span>Objetivo</span><textarea bind:value={step.objective} maxlength="60000" rows="2"></textarea></label>
          <label class="field"><span>Acción</span><textarea bind:value={step.actions} maxlength="60000" rows="3" required></textarea></label>
          <label class="field"><span>Resultado esperado</span><textarea bind:value={step.expected} maxlength="60000" rows="2"></textarea></label>
          <label class="field"><span>Orientación siguiente</span><textarea bind:value={step.next} maxlength="60000" rows="2"></textarea></label>
          <label class="field"><span>Añadir herramienta recomendada</span><select onchange={(event) => addReference(step, event.currentTarget)} disabled={!!catalog.error || !scopedTools.length}>
            <option value="">Selecciona una herramienta</option>
            {#each scopedTools.filter(tool => !step.tools.some(ref => ref.id === tool.id)) as tool (tool.id)}<option value={tool.id}>{tool.name} ({tool.id})</option>{/each}
          </select></label>
          {#each step.tools as tool (tool.id)}<div class="actions"><span>{tool.name}</span><button type="button" class="query" onclick={() => { step.tools = step.tools.filter(ref => ref.id !== tool.id); }}>Quitar referencia: {tool.name}</button></div>{/each}
        </fieldset>
      {/each}
    {/if}
    <div class="actions block"><button class={editor === "delete" ? "danger" : "primary"} disabled={busy || !!snapshot.error}>{editor === "delete" ? "Confirmar eliminación" : "Guardar metodología"}</button><button type="button" onclick={() => { editorOpen = false; }}>Cancelar</button></div>
  </form>
</Modal>

<style>
  .route-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px; }
  .route-tab { display: inline-flex; align-items: center; padding: 10px 14px; min-height: var(--control-h); text-decoration: none; font: 650 12px/1.25 var(--sans); color: var(--text); background: var(--soft); border: 1px solid var(--edge); border-radius: var(--radius); }
  .route-tab:hover { border-color: var(--b); color: var(--b); }
  .route-tab[aria-current="page"] { background: #e8ff4815; border-color: var(--a); color: var(--a); box-shadow: inset 0 -2px var(--a); }
  .step { display: grid; grid-template-columns: 52px minmax(0, 1fr); padding: 20px 0; border-bottom: 1px solid var(--line); }
  .step:last-child { border-bottom: 0; }
  .stepnum { color: var(--b); border-left: 3px solid var(--pink); padding-left: 12px; font: 700 26px/1.4 var(--mono); }
  .step-body { min-width: 0; padding-left: 14px; }
  .step-body p { margin: 6px 0; }
  .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  .block, .steps, .progress { margin-top: var(--space-3); }
  .steps { display: grid; gap: 0; }
  .step-header { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3); }
  .step-header h3 { margin: 0; }
  .step-header label { margin-left: auto; }
  .text-block { white-space: pre-wrap; overflow-wrap: anywhere; max-width: none; }
  .progress { display: flex; flex-wrap: wrap; gap: var(--space-2); align-items: center; }
  .progress progress { width: 12rem; margin: 0; }
</style>
