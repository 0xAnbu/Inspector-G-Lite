<script lang="ts" module>
  import type { Scope } from "./api";
  import type { InputType } from "./knowledge";

  type FileInfo = { id: string; name: string; media_type: string; size: number; sha256: string };
  type Query = {
    kind: InputType | ""; value: string; context: string;
    file: File | null; original: FileInfo | null; selection: string[] | null; advanced: boolean;
  };
  type Replay = { scope: Scope; form: Query };
  type Session = { form: Query; replay: Replay | null; historyScope: Scope | "all"; historyOpen: boolean };
  const drafts = new Map<string, Session>();
  const blank = (kind: Query["kind"] = ""): Query => ({
    kind, value: "", context: "", file: null, original: null, selection: null, advanced: false,
  });
</script>

<script lang="ts">
  import { onMount, untrack } from "svelte";
  import Modal from "../components/ui/Modal.svelte";
  import { json, request, routeParams } from "./api";
  import { costs, errorText, scopeNames, statuses, templateDestination, types,
    type Cost, type Progress, type Route, type Snapshot, type Statistics, type Status, type Template,
    type Method } from "./knowledge";

  let { caseId, scope }: { caseId: string; scope: Scope } = $props();
  const key = untrack(() => `${caseId}/${scope}`);
  let draft = $state<Session>(untrack(() => drafts.get(key) ?? {
    form: blank(), replay: null, historyScope: scope, historyOpen: false,
  }));
  $effect(() => { drafts.set(key, $state.snapshot(draft)); });

  const states = {
    pending: "Pendiente", running: "En ejecución", completed: "Completada", no_results: "Sin resultados",
    partial: "Parcial", failed: "Fallida", cancelled: "Cancelada", timeout: "Tiempo agotado", interrupted: "Interrumpida",
  } as const;
  type Job = { id: string; scope: Scope; tool_name: string; tool_version: string; adapter_id: string; kind: InputType;
    input: string; params: { context: string | null }; created_at: string; started_at: string | null;
    ended_at: string | null; error: string | null; state: keyof typeof states };
  type Engine = { id: string; name: string; input_types: InputType[]; pin: string; version: string | null;
    available: boolean; blocked: boolean; reason: string | null; network: boolean; cost: Cost | null };
  type Recommendation = { id: string; name: string; description: string; favorite: boolean;
    status: Status | null; cost: Cost | null; url: string | null; template: Template | null };
  type Recommendations = { adapters: string[]; entries: Recommendation[] };
  type Group = { id: string; title: string; state: "pending" | "validated"; observation_count: number;
    tool_count: number; tool_names: string[] };
  type Dashboard = { counts: Record<"active" | "observations" | "validated" | "pending", number>; groups: Group[];
    recent: { id: string; title: string; description: string; kind: string; state: Group["state"]; acquired_at: string }[] };
  type ExternalPreview = { name: string; url: string; domain: string; value: string | null };

  const cardLabels = [
    { key: "active", label: "Evidencias únicas", caption: "Evidencias activas", href: "#/evidencias" },
    { key: "observations", label: "Observaciones", caption: "Resultados antes de agrupar", href: null },
    { key: "validated", label: "Validadas", caption: "Método registrado", href: "#/evidencias?state=validated" },
    { key: "pending", label: "Por revisar", caption: "Pendientes de validación", href: "#/evidencias?state=pending" },
  ] as const;
  const formatDate = new Intl.DateTimeFormat("es", { dateStyle: "short", timeStyle: "short" });
  const active = (job: Job) => job.state === "pending" || job.state === "running";
  const fileKind = (kind: Query["kind"]) => kind === "file" || kind === "image";
  const scopeQuery = $derived(new URLSearchParams({ scope }));
  const casePath = $derived(`/api/cases/${encodeURIComponent(caseId)}`);
  const form = $derived(draft.replay?.form ?? draft.form);
  const formScope = $derived(draft.replay?.scope ?? scope);
  const life = new AbortController();

  let starting = $state<{ id: InputType; name: string }[]>([]);
  let inventory = $state<Engine[]>([]);
  let parallelism = $state<number | null>(null);
  let recommendations = $state<Recommendations | null>(null);
  let jobs = $state<Job[]>([]);
  let loadedJobs = $state(false);
  let dashboard = $state<Dashboard | null>(null);
  let statistics = $state<Statistics | null>(null);
  let progress = $state<Progress | null>(null);
  let routes = $state<Route[]>([]);
  let errors = $state<Record<string, string>>({});
  let operationError = $state("");
  let authorized = $state(false);
  let submitting = $state(false);
  let replayLoading = $state(false);
  let waitingCancel = $state<string[]>([]);
  let external = $state<ExternalPreview | null>(null);
  let externalOpen = $state(false);
  let observationsOpen = $state(false);
  let lastJobsSignature: string | undefined;
  let pollTimer: ReturnType<typeof setTimeout> | undefined;
  let polling = false;

  const matching = $derived(inventory.filter(engine => form.kind && engine.input_types.includes(form.kind)));
  const eligible = $derived(matching.filter(engine => !engineBlock(engine)));
  const selection = $derived(form.selection === null
    ? eligible.filter(engine => engine.cost === "free" && !engine.network).map(engine => engine.id)
    : eligible.filter(engine => form.selection?.includes(engine.id)).map(engine => engine.id));
  const visibleRecommendations = $derived(recommendations?.entries ?? []);
  const inFlight = $derived(jobs.filter(active));
  const historyJobs = $derived(jobs.filter(job => draft.historyScope === "all" || job.scope === draft.historyScope));
  const route = $derived(routes.find(item => draft.form.kind && item.input_types.includes(draft.form.kind)) ??
    routes.find(item => !item.input_types.length));
  const routeProgress = $derived(progress?.routes.find(item => item.id === route?.id));
  const canSubmit = $derived(authorized && !!form.kind && selection.length > 0 && !submitting && !replayLoading &&
    (fileKind(form.kind) ? Boolean(form.file || form.original) : Boolean(form.value.trim())));

  function engineBlock(engine: Engine) {
    if (!engine.available) return engine.reason || "Motor no disponible.";
    if (!recommendations) return "No se ha podido confirmar la entrada del catálogo.";
    if (!recommendations.adapters.includes(engine.id)) return "Sin entrada activa en este ámbito del catálogo.";
    if ((engine.id === "phoneinfoga" || engine.id === "ignorant") && form.value.trim() && !form.value.trim().startsWith("+"))
      return "Requiere número internacional con prefijo +.";
    return "";
  }

  function toggleEngine(id: string) {
    form.selection = selection.includes(id) ? selection.filter(current => current !== id) : [...selection, id];
    authorized = false;
  }

  function changeKind(kind: InputType) {
    Object.assign(form, blank(kind));
    authorized = false;
    operationError = "";
  }

  async function load<T>(name: string, path: string, assign: (value: T) => void, signal = life.signal) {
    try {
      const data = await request<T>(path, { signal });
      if (!signal.aborted) { assign(data); delete errors[name]; }
    } catch (error) {
      if (!signal.aborted) errors[name] = errorText(error);
    }
  }

  $effect(() => {
    const activeScope = formScope;
    const controller = new AbortController();
    starting = [];
    void load<typeof starting>("Tipos de dato", `/api/starting-types/${activeScope}`, data => {
      starting = data;
      if (data[0] && !data.some(item => item.id === form.kind)) changeKind(data[0].id);
    }, controller.signal);
    return () => controller.abort();
  });

  $effect(() => {
    const { kind } = form;
    const activeScope = formScope;
    const controller = new AbortController();
    recommendations = null;
    if (kind) void load<Recommendations>("Catálogo", `/api/investigation/recommendations?${new URLSearchParams({ scope: activeScope, kind })}`, data => {
      recommendations = data;
    }, controller.signal);
    return () => controller.abort();
  });

  async function reloadDashboard() {
    const statsQuery = new URLSearchParams({ case_id: caseId, scope });
    await Promise.all([
      load<Dashboard>("Evidencias", `${casePath}/investigation?${scopeQuery}`, data => { dashboard = data; }),
      load<Statistics>("Estadísticas", `/api/statistics?${statsQuery}`, data => { statistics = data; }),
    ]);
  }

  async function poll() {
    if (polling || life.signal.aborted) return;
    clearTimeout(pollTimer);
    polling = true;
    let changed = lastJobsSignature === undefined;
    await load<Job[]>("Historial", `${casePath}/executions`, data => {
      const signature = data.map(job => `${job.id}:${job.state}`).join(",");
      changed = changed || signature !== lastJobsSignature || dashboard === null || statistics === null;
      lastJobsSignature = signature;
      jobs = data;
      loadedJobs = true;
    });
    if (changed && !life.signal.aborted) await reloadDashboard();
    polling = false;
    if (!life.signal.aborted) pollTimer = setTimeout(() => void poll(), inFlight.length ? 900 : 6000);
  }

  function syncHash() {
    observationsOpen = location.hash.startsWith("#/investigar?") && routeParams().get("observaciones") === "1";
  }

  function openObservations() {
    history.pushState({ investigationObservations: true }, "", "#/investigar?observaciones=1");
    syncHash();
  }

  function closeObservations() {
    if (routeParams().get("observaciones") !== "1" || !location.hash.startsWith("#/investigar?")) return;
    if (history.state?.investigationObservations) history.back();
    else history.replaceState(null, "", "#/investigar");
  }

  onMount(() => {
    syncHash();
    void load<{ engines: Engine[]; parallelism: number }>("Motores", "/api/engines", data => {
      inventory = data.engines;
      parallelism = data.parallelism;
    });
    void load<Snapshot<Method>>("Metodología", "/api/knowledge/methodology", snapshot => {
      routes = snapshot.data?.routes.filter(item => item.scope === scope) ?? [];
    });
    void load<Progress>("Progreso metodológico", `/api/knowledge/progress/${encodeURIComponent(caseId)}/${scope}`, data => {
      progress = data;
    });
    void poll();
    return () => { life.abort(); clearTimeout(pollTimer); };
  });

  async function submit(event: SubmitEvent) {
    event.preventDefault();
    if (!canSubmit || !form.kind) return;
    const query = form;
    const path = casePath;
    const kind = form.kind;
    const targetScope = formScope;
    const picked = [...selection];
    const localFile = form.file;
    const file = form.original;
    const context = form.context.trim();
    const input = form.value;
    submitting = true;
    operationError = "";
    try {
      let value = input;
      if (fileKind(kind)) {
        if (file) value = file.id;
        else if (localFile) {
          if (localFile.size > 32 * 1024 * 1024) throw new Error("El archivo supera el límite de 32 MiB.");
          const body = new FormData();
          body.set("file", localFile);
          const original = await request<FileInfo>(`${path}/execution-input`, { method: "POST", body });
          value = original.id;
          if (!life.signal.aborted && form === query) { query.original = original; query.file = null; }
        }
      }
      // A deliberate submission keeps its data context if the view is left during upload.
      await request<Job[]>(`${path}/executions`, json({ scope: targetScope, kind, value,
        context: context ? (kind === "phone" ? context.toUpperCase() : context) : null, tool_ids: picked,
        request_id: crypto.randomUUID().replaceAll("-", ""), authorized: true }));
      if (!life.signal.aborted) { authorized = false; void poll(); }
    } catch (error) {
      if (!life.signal.aborted) operationError = errorText(error);
    } finally {
      if (!life.signal.aborted) submitting = false;
    }
  }

  async function cancel(job: Job) {
    waitingCancel = [...waitingCancel, job.id];
    operationError = "";
    try { await request(`${casePath}/executions/${job.id}/cancel`, { method: "POST" }); }
    catch (error) { if (!life.signal.aborted) operationError = errorText(error); }
    finally {
      if (!life.signal.aborted) {
        waitingCancel = waitingCancel.filter(id => id !== job.id);
        void poll();
      }
    }
  }

  async function prepareReplay(job: Job) {
    replayLoading = true;
    operationError = "";
    authorized = false;
    try {
      const original = fileKind(job.kind)
        ? await request<FileInfo>(`${casePath}/execution-input/${job.input}`, { signal: life.signal }) : null;
      if (life.signal.aborted) return;
      draft.replay = { scope: job.scope, form: { ...blank(job.kind), value: original ? "" : job.input,
        original, context: job.params.context ?? "", advanced: !!job.params.context, selection: [job.adapter_id] } };
      document.getElementById("starting-kind")?.focus();
      document.getElementById("investigation-start")?.scrollIntoView();
    } catch (error) {
      if (!life.signal.aborted) operationError = errorText(error);
    } finally {
      if (!life.signal.aborted) replayLoading = false;
    }
  }

  function https(url: string | null | undefined): URL | null {
    if (!url) return null;
    try {
      const target = new URL(url);
      return target.protocol === "https:" && !target.username && !target.password ? target : null;
    } catch { return null; }
  }

  function prepareExternal(row: Recommendation, useTemplate: boolean) {
    operationError = "";
    const template = useTemplate ? row.template : null;
    const value = template ? form.value.trim() : null;
    const url = template ? templateDestination(template, form.value) : row.url;
    const target = https(url);
    if (!target || !url) { operationError = "No hay un destino HTTPS válido para esta acción."; return; }
    external = { name: row.name, domain: target.host, url, value };
    externalOpen = true;
  }

  function openExternal() {
    if (!external || !externalOpen) return;
    // The destination and starting datum are never put in navigation state or linked before consent.
    window.open(external.url, "_blank", "noopener,noreferrer");
    externalOpen = false;
  }
</script>

<svelte:window onhashchange={syncHash} onpopstate={syncHash} />

<div class="stats">
  {#each cardLabels as card (card.key)}
    {#snippet content()}
      <span class="eyebrow">{card.label}</span>
      <span class="num">{dashboard?.counts[card.key] ?? "—"}</span>
      <span class="small">{card.caption}</span>
    {/snippet}
    {#if card.href}<a class="stat" href={card.href}>{@render content()}</a>
    {:else}<button type="button" class="stat" onclick={openObservations}>{@render content()}</button>{/if}
  {/each}
</div>

{#each Object.entries(errors) as [section, message] (section)}
  <p class="notice error" role="alert">{section}: {message}</p>
{/each}

<div class="box">
<form id="investigation-start" onsubmit={submit}>
  <div class="sectionhead">
    <h2>{draft.replay ? "Revisar parámetros de repetición" : "Nuevo dato de partida"}</h2>
    <span class="badge accent">{scopeNames[formScope]}</span>
  </div>
  {#if draft.replay}
    <div class="row">
      <p>Se creará una ejecución nueva en el ámbito original. Revisa el dato, los motores y la autorización.</p>
      <button type="button" disabled={submitting} onclick={() => { draft.replay = null; authorized = false; operationError = ""; }}>Volver al dato nuevo</button>
    </div>
  {/if}
  <div class="fieldrow">
    <label class="field">Tipo de dato
      <select id="starting-kind" value={form.kind} disabled={submitting || !starting.length}
        onchange={event => changeKind(event.currentTarget.value as InputType)}>
        {#if !starting.length}<option value="">Sin tipos disponibles</option>{/if}
        {#each starting as item (item.id)}<option value={item.id}>{item.name}</option>{/each}
      </select>
    </label>
    {#if fileKind(form.kind)}
      <label class="field">Archivo local
        <input type="file" disabled={submitting}
          accept={form.kind === "image" ? "image/jpeg,image/png,image/gif,image/tiff,image/webp" : "image/jpeg,image/png,image/gif,image/tiff,image/webp,application/pdf"}
          onchange={event => { form.file = event.currentTarget.files?.[0] ?? null; form.original = null; authorized = false; }} />
      </label>
    {:else}
      <label class="field">Valor
        <input bind:value={form.value} oninput={() => { authorized = false; }} disabled={submitting || !form.kind}
          maxlength={form.kind === "url" ? 2048 : 300} autocomplete="off" />
      </label>
    {/if}
  </div>
  {#if fileKind(form.kind)}
    <p class="small">JPEG, PNG, GIF, TIFF, WebP{form.kind === "file" ? " o PDF" : ""}; máximo 32 MiB.</p>
    {#if form.file}<p class="small">Seleccionado: {form.file.name}</p>{/if}
    {#if form.original}
      <p class="small breakable">Original conservado: <a href={`${casePath}/execution-input/${form.original.id}/download`}>{form.original.name}</a> · SHA-256 {form.original.sha256}</p>
    {/if}
  {/if}
  {#if form.kind === "phone" || form.kind === "company_name" || form.kind === "company_registry"}
    <details bind:open={form.advanced}>
      <summary>Opciones avanzadas</summary>
      <label class="field">{form.kind === "phone" ? "Región de numeración (ISO, p. ej. ES)" : "Jurisdicción de la organización"}
        <input bind:value={form.context} oninput={() => { authorized = false; }} disabled={submitting} maxlength={form.kind === "phone" ? 2 : 100} autocomplete="off" />
      </label>
      {#if form.kind === "phone"}<p class="small">Necesaria para Phonenumbers si el número no empieza con +.</p>{/if}
    </details>
  {/if}
  <hr />
  <div class="sectionhead">
    <h2>Herramientas locales</h2><span class="small">{selection.length} seleccionadas</span>
  </div>
  {#if matching.length}
    <div class="tools" aria-label="Motores compatibles">
      {#each matching as engine (engine.id)}
        {@const blocked = engineBlock(engine)}
        <label class="engine" class:unavailable={Boolean(blocked)}>
          <input type="checkbox" checked={selection.includes(engine.id)} disabled={submitting || Boolean(blocked)} onchange={() => toggleEngine(engine.id)} />
          <span><strong>{engine.name}</strong> <span class="small">{engine.version ? `v${engine.version}` : `versión requerida ${engine.pin}`}</span><br />
            <span class="small">{blocked ? `${engine.blocked ? "Bloqueado" : "No disponible"} · ${blocked}` : engine.network ? "Disponible · Envía el dato a servicios públicos" : "Disponible · Sin conexión"}</span>
          </span>
        </label>
      {/each}
    </div>
  {:else if form.kind && parallelism !== null}<p>No hay motores locales compatibles con este tipo de dato.</p>{/if}
  <label class="authorization"><input type="checkbox" bind:checked={authorized} disabled={submitting} /> Confirmo que el dato es propio o tengo autorización para analizarlo{selection.some(id => matching.find(engine => engine.id === id)?.network) ? " y para transmitirlo a los servicios públicos que consultan los motores seleccionados" : ""}.</label>
  <div class="row actions">
    <button type="button" class="ghost" disabled={!eligible.length || submitting} onclick={() => {
      form.selection = selection.length === eligible.length ? [] : eligible.map(engine => engine.id); authorized = false;
    }}>{eligible.length && selection.length === eligible.length ? "Deseleccionar todas" : "Seleccionar todas las elegibles"}</button>
    <button type="submit" class="primary" disabled={!canSubmit}>{submitting ? "Enviando…" : draft.replay ? "Repetir ejecución" : "▷ Ejecutar"}</button>
  </div>
  {#if operationError}<p class="notice error" role="alert">{operationError}</p>{/if}
</form>

<section class="run-progress">
  <div class="sectionhead">
    <h2>Progreso de ejecución</h2>
    {#if parallelism !== null}<span class="badge">{inFlight.length} en curso · {parallelism} simultáneas como máximo</span>{/if}
  </div>
  {#if loadedJobs && !inFlight.length}<p>No hay ejecuciones en curso.</p>{/if}
  {#each inFlight as job (job.id)}
    <div class="job">
      <div>
        <strong>{job.tool_name}</strong> <span class="badge">{states[job.state]}</span>
        <div class="small">{scopeNames[job.scope]} · {types[job.kind]}</div>
        {#if job.state === "running"}<progress aria-label={`Progreso de ${job.tool_name} (sin porcentaje disponible)`}></progress>{/if}
      </div>
      <button type="button" disabled={waitingCancel.includes(job.id)} onclick={() => void cancel(job)}>{waitingCancel.includes(job.id) ? "Cancelando…" : "Cancelar"}</button>
    </div>
  {/each}
  <details bind:open={draft.historyOpen}>
    <summary>Historial de consultas · {loadedJobs ? historyJobs.length : "—"}</summary>
    <label class="field history-filter">Ámbito del historial
      <select bind:value={draft.historyScope}>
        <option value="people">Persona</option><option value="companies">Empresa</option><option value="all">Todos</option>
      </select>
    </label>
    {#if loadedJobs && !historyJobs.length}<p>No hay ejecuciones para este ámbito.</p>{/if}
    {#each historyJobs as job (job.id)}
      <div class="job">
        <div class="breakable">
          <strong>{job.tool_name} · v{job.tool_version}</strong> <span class="badge">{states[job.state]}</span>
          <div class="small">{scopeNames[job.scope]} · {types[job.kind]} · <time datetime={job.created_at}>{formatDate.format(new Date(job.created_at))}</time></div>
          {#if job.started_at}<div class="small">Inicio: {formatDate.format(new Date(job.started_at))}{job.ended_at ? ` · Fin: ${formatDate.format(new Date(job.ended_at))}` : ""}</div>{/if}
          {#if fileKind(job.kind)}<a class="small" href={`${casePath}/execution-input/${job.input}/download`}>Descargar original</a>
          {:else}<span class="small">Dato: {job.input}</span>{/if}
          {#if job.params.context}<div class="small">Contexto: {job.params.context}</div>{/if}
          {#if job.error}<div class="small">{job.error}</div>{/if}
        </div>
        {#if !active(job)}<button type="button" disabled={submitting || replayLoading} onclick={() => void prepareReplay(job)}>Preparar repetición</button>{/if}
      </div>
    {/each}
  </details>
</section>
</div>

<details class="box recommendations" open>
  <summary class="sectionhead"><span><span class="eyebrow">Siguiente paso</span><h2>Recomendaciones web</h2></span><span class="badge">{scopeNames[formScope]} · {visibleRecommendations.length}</span></summary>
  <p class="small">No se ejecutan automáticamente. El nombre abre el sitio oficial; la consulta con el dato requiere previsualización y autorización.</p>
  {#if recommendations}
    {#each visibleRecommendations as row (row.id)}
      <article class="recommendation">
        <div>
          {#if https(row.url)}<a class="tool-link" href={row.url} target="_blank" rel="noopener noreferrer">{row.name}</a>{:else}<span class="tool-link plain">{row.name}</span>{/if}
          {#if row.favorite}<span class="badge accent">Favorita</span>{/if}
          <div class="small">{row.status ? statuses[row.status] : "Estado -"} · {row.cost ? costs[row.cost] : "Coste -"}{row.description ? ` · ${row.description}` : ""}</div>
        </div>
        {#if https(row.template?.url)}<button type="button" disabled={!form.value.trim()} onclick={() => prepareExternal(row, true)}>Previsualizar consulta</button>{/if}
      </article>
    {:else}<p>No hay recomendaciones compatibles.</p>{/each}
  {/if}
</details>

<section aria-labelledby="investigation-recent">
  <div class="sectionhead">
    <h2 id="investigation-recent">Evidencias recientes</h2><a class="ghost action-link" href="#/evidencias">Ver todas →</a>
  </div>
  {#if dashboard?.recent.length}
    <div class="recent">
      {#each dashboard.recent as evidence (evidence.id)}
        <a class="card recent-card" href={`#/evidencias?evidence=${evidence.id}`}>
          <span class="badge" class:ok={evidence.state === "validated"} class:warn={evidence.state === "pending"}>{evidence.state === "validated" ? "Validada" : "Pendiente"}</span>
          <h3>{evidence.title}</h3>
          <p>{evidence.description}</p>
          <time class="small" datetime={evidence.acquired_at}>{formatDate.format(new Date(evidence.acquired_at))}</time>
        </a>
      {/each}
    </div>
  {:else if dashboard}<p>No hay evidencias activas en este ámbito. <a href="#/evidencias?add=1">Añadir evidencia manual</a></p>{/if}
</section>

<section class="box lower">
  <div class="sectionhead"><h2>Progreso metodológico</h2>
    <a class="ghost action-link" href={route ? `#/metodologia?route=${encodeURIComponent(route.id)}` : "#/metodologia"}>{route ? "Abrir ruta" : "Consultar rutas"}</a>
  </div>
  {#if route}
    <h3>{route.title}</h3>
    {#if routeProgress?.total}
      <progress value={routeProgress.completed.length} max={routeProgress.total} aria-label="Pasos completados"></progress>
      <span class="small">{routeProgress.completed.length}/{routeProgress.total} pasos · {Math.round(100 * routeProgress.completed.length / routeProgress.total)} %</span>
    {:else if routeProgress}<p>La ruta no tiene pasos.</p>{/if}
  {:else if progress}<p>No hay ruta en este ámbito.</p>{/if}
</section>

{#if statistics}
  <details class="box">
    <summary>Estadísticas de herramientas · {scopeNames[scope]}</summary>
    {#if statistics.tools.length}
      <div class="table-wrap">
        <table>
          <thead><tr><th>Herramienta</th><th>Activas</th><th>Validadas</th><th>Informes</th><th>Ejecuciones</th></tr></thead>
          <tbody>
            {#each statistics.tools as tool (tool.tool_id)}
              <tr><th scope="row">{tool.tool_name || tool.tool_id}</th><td>{tool.active_evidence}</td><td>{tool.validated_evidence}</td><td>{tool.reports}</td><td>{tool.executions}</td></tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else}<p>Todavía no hay actividad registrada.</p>{/if}
  </details>
{/if}

<Modal bind:open={observationsOpen} title="Observaciones agrupadas" eyebrow={scopeNames[scope]} onclose={closeObservations}>
  {#if dashboard}
    {#each dashboard.groups as group (group.id)}
      <article class="job">
        <div class="breakable">
          <a href={`#/evidencias?evidence=${group.id}`}>{group.title}</a>
          <div class="small">{group.observation_count} observaciones · {group.tool_count} herramientas</div>
          {#if group.tool_names.length}<div class="small">{group.tool_names.join(" · ")}</div>{/if}
        </div>
      </article>
    {:else}<p>No hay observaciones en evidencias activas.</p>{/each}
  {:else if errors.Evidencias}<p role="alert">{errors.Evidencias}</p>
  {:else}<p role="status">Cargando observaciones…</p>{/if}
</Modal>

<Modal bind:open={externalOpen} title="Confirmar acceso externo" eyebrow={external?.name} onclose={() => { external = null; }}>
  {#if external}
    <p>Vas a abrir una nueva pestaña fuera de Inspector-G.</p>
    <dl class="breakable">
      <dt>Dominio de destino</dt><dd>{external.domain}</dd>
      <dt>URL exacta</dt><dd class="mono">{external.url}</dd>
      <dt>Dato transmitido</dt><dd>{external.value ?? "No se añade ningún dato del expediente al enlace oficial."}</dd>
    </dl>
    <div class="row actions">
      <button type="button" onclick={() => { externalOpen = false; }}>Cancelar</button>
      <button type="button" class="primary" onclick={openExternal}>Autorizar y abrir</button>
    </div>
  {/if}
</Modal>

<style>
  .stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-block: 0 20px; }
  .stat { border: 0; border-radius: 0; text-align: left; letter-spacing: normal; }
  .stat .num { display: block; }
  button.stat:hover::before { background: var(--a); }
  .stat .eyebrow { overflow-wrap: anywhere; }
  .tools { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr)); gap: 10px; }
  .engine { display: flex; align-items: start; gap: 8px; padding: 10px 12px; border: 1px solid var(--line); }
  .unavailable { background: var(--frame-fill); }
  .engine input, .authorization input { margin-top: 0.3em; flex: none; }
  .authorization { display: flex; align-items: start; gap: 0.4em; margin: 16px 0; }
  .run-progress { border-top: 1px solid var(--line); margin-top: 18px; padding-top: 14px; }
  .actions { justify-content: space-between; }
  .action-link { min-height: var(--control-h); padding: 10px 14px; }
  .job, .recommendation { display: flex; align-items: start; justify-content: space-between; gap: 12px; padding: 12px 0; border-top: 1px solid var(--line); }
  .job > button { flex: none; }
  .job progress { width: min(100%, 24rem); }
  .recommendation { flex-wrap: wrap; }
  .recommendations > summary { display: flex; justify-content: space-between; align-items: center; cursor: pointer; list-style: none; margin-bottom: 8px; }
  .recommendations > summary h2 { display: inline-block; margin: 4px 0 0; border-left: 3px solid var(--pink); padding-left: 10px; color: var(--text); font-size: 17px; }
  .recommendations > summary .eyebrow { display: block; }
  .recommendations > summary::after { content: "▾"; color: var(--b); margin-left: 12px; }
  .recommendations:not([open]) > summary::after { content: "▸"; }
  .tool-link { color: var(--b); font-weight: 700; font-size: 14px; text-decoration: none; margin-right: 8px; }
  a.tool-link:hover { color: var(--a); text-decoration: underline; }
  .tool-link.plain { color: var(--text); }
  summary { cursor: pointer; color: var(--b); padding-block: 10px; }
  .history-filter { max-width: 22rem; }
  .recent { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
  .recent-card { color: inherit; text-decoration: none; overflow-wrap: anywhere; }
  .recent-card h3 { margin-top: 8px; }
  .recent-card p { color: var(--muted); line-clamp: 3; -webkit-line-clamp: 3; -webkit-box-orient: vertical; display: -webkit-box; overflow: hidden; }
  .lower { margin-top: 20px; }
  .lower progress { margin-right: 8px; }
  .breakable { min-width: 0; overflow-wrap: anywhere; }
  dl { margin-block: 12px; }
  dt { color: var(--b); font-weight: 650; }
  dd { margin: 0 0 10px; }
  .table-wrap { overflow: auto; }
  @media (max-width: 1060px) { .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 690px) { .recent { grid-template-columns: minmax(0, 1fr); } .job { flex-wrap: wrap; } }
</style>
