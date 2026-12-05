<script lang="ts">
  import Modal from "../components/ui/Modal.svelte";
  import { json, request, type Scope } from "./api";
  import { describe, evidencePath, hashHref, kindName, kinds, methods, stamp, stateClass, states,
           type EvidenceDetail, type EvidenceRow } from "./evidence";
  import EvidenceDetailLite from "./EvidenceDetailLite.svelte";
  import EvidenceFormLite from "./EvidenceFormLite.svelte";
  import GraphLite from "./GraphLite.svelte";

  let { caseId, scope }: { caseId?: string; scope: Scope } = $props();
  const readHash = () => new URLSearchParams(location.hash.split("?")[1] ?? "");
  let params = $state.raw(readHash());
  let effectiveScope = $derived<Scope>(params.get("scope") === "companies" ? "companies" : params.get("scope") === "people" ? "people" : scope);
  let listState = $derived(params.get("state") || "active");
  let currentKind = $derived(params.get("kind") || "");
  let query = $derived(params.get("q") || "");
  let graph = $derived(params.get("view") === "graph");
  let selected = $derived(params.get("evidence"));
  let search = $state("");
  let cards = $state.raw<EvidenceRow[]>([]);
  let detail = $state.raw<EvidenceDetail | null>(null);
  let loading = $state(false);
  let listError = $state("");
  let detailError = $state("");
  let refresh = $state(0);
  let addOpen = $state(false);
  let detailOpen = $state(false);
  let reviewing = $state<string | null>(null);
  let reviewError = $state("");

  const href = (patch: Record<string, string | undefined>) => hashHref(params, patch);
  function go(patch: Record<string, string | undefined>) { location.hash = href(patch); }
  function sync() { if (location.hash.split("?")[0] === "#/evidencias") params = readHash(); }

  $effect(() => { search = query; });
  $effect(() => {
    addOpen = !!caseId && params.get("add") === "1";
    detailOpen = !!caseId && !!selected;
  });
  $effect(() => {
    const id = caseId;
    const selectedScope = effectiveScope;
    const filters = {state: listState, kind: currentKind, q: query};
    void refresh;
    listError = "";
    if (!id) { cards = []; return; }
    const controller = new AbortController();
    loading = true;
    request<EvidenceRow[]>(evidencePath(id, selectedScope, "", filters), {signal: controller.signal}).then(rows => {
      if (!controller.signal.aborted) cards = rows;
    }).catch(error => {
      if (!controller.signal.aborted) { cards = []; listError = describe(error); }
    }).finally(() => { if (!controller.signal.aborted) loading = false; });
    return () => controller.abort();
  });
  $effect(() => {
    const id = caseId;
    const evidenceId = selected;
    const selectedScope = effectiveScope;
    detail = null;
    detailError = "";
    if (!id || !evidenceId) return;
    const controller = new AbortController();
    request<EvidenceDetail>(evidencePath(id, selectedScope, "/" + encodeURIComponent(evidenceId)), {signal: controller.signal}).then(row => {
      if (!controller.signal.aborted) detail = row;
    }).catch(error => { if (!controller.signal.aborted) detailError = describe(error); });
    return () => controller.abort();
  });

  function update(row: EvidenceDetail) { detail = row; refresh += 1; }
  // Quick review from the card: validating here always records the "manual" method.
  async function quickReview(card: EvidenceRow, state: "pending" | "validated" | "discarded") {
    if (!caseId || reviewing) return;
    reviewing = card.id;
    reviewError = "";
    try {
      const payload = state === "validated" ? {state, method: "manual", confidence: null} : {state};
      const row = await request<EvidenceDetail>(evidencePath(caseId, effectiveScope, `/${encodeURIComponent(card.id)}/state`), json(payload));
      if (detail?.id === row.id) detail = row;
      refresh += 1;
    } catch (problem) { reviewError = describe(problem); }
    finally { reviewing = null; }
  }
  function openEvidence(id: string) { go({evidence: id, add: undefined}); }
  function closeDetail() {
    if (location.hash.split("?")[0] === "#/evidencias" && readHash().has("evidence")) go({evidence: undefined});
  }
  function closeAdd() {
    if (location.hash.split("?")[0] === "#/evidencias" && readHash().has("add")) go({add: undefined});
  }
</script>

<svelte:window onhashchange={sync} />

<section aria-labelledby="evidence-heading">
  <div class="sticky">
    <header class="title">
      <div>
        <div class="eyebrow">02 / Corroboración</div>
        <h1 id="evidence-heading">Evidencias</h1>
        <p>Una ficha por hecho observado, múltiples herramientas y fuentes por ficha.</p>
      </div>
      {#if caseId}<a class="primary action" href={href({add: "1", evidence: undefined})}>＋ Añadir evidencia</a>{/if}
    </header>
    {#if caseId}
      <div class="filters">
        <nav class="modes" aria-label="Vista de evidencias">
          <a class:current={!graph} href={href({view: undefined, evidence: undefined, add: undefined})} aria-current={!graph ? "page" : undefined}>Tarjetas</a>
          <a class:current={graph} href={href({view: "graph", evidence: undefined, add: undefined})} aria-current={graph ? "page" : undefined}>Grafo</a>
        </nav>
        <label class="sr-label">Ámbito de evidencia
          <select value={effectiveScope} onchange={(event) => go({scope: event.currentTarget.value === scope ? undefined : event.currentTarget.value, evidence: undefined})}>
            <option value="people">Personas</option><option value="companies">Empresas</option>
          </select>
        </label>
        {#if !graph}
          <form onsubmit={(event) => { event.preventDefault(); go({q: search.trim(), evidence: undefined}); }}>
            <label class="sr-label">Buscar evidencias
              <input type="search" bind:value={search} placeholder="Título, URL, fuente o herramienta…" />
            </label>
            <button type="submit">Buscar</button>
          </form>
          <label class="sr-label">Estado de evidencia
            <select value={listState} onchange={(event) => go({state: event.currentTarget.value === "active" ? undefined : event.currentTarget.value, evidence: undefined})}>
              <option value="active">Activas</option>
              {#each Object.entries(states) as [id, label] (id)}<option value={id}>{label}</option>{/each}
              <option value="all">Todos los estados</option>
            </select>
          </label>
          <label class="sr-label">Tipo de evidencia
            <select value={currentKind} onchange={(event) => go({kind: event.currentTarget.value, evidence: undefined})}>
              <option value="">Todos los tipos</option>
              {#each [...new Set([...Object.keys(kinds).filter(id => id !== "evidence"), currentKind, ...cards.map(row => row.kind)])].filter(Boolean) as id (id)}
                <option value={id}>{kindName(id)}</option>
              {/each}
            </select>
          </label>
        {/if}
      </div>
    {/if}
  </div>

  {#if !caseId}
    <section class="box empty"><h2>Sin expediente activo</h2><p>Abre o crea un expediente para consultar y añadir evidencias.</p></section>
  {:else if graph}
    {#key `${caseId}/${effectiveScope}`}
      <GraphLite {caseId} scope={effectiveScope} {refresh} evidenceHref={(id) => href({evidence: id, add: undefined})} onnew={() => { refresh += 1; }} />
    {/key}
  {:else if listError}
    <p role="alert" class="error">{listError}</p>
  {:else if loading && !cards.length}
    <p role="status">Cargando evidencias…</p>
  {:else if !cards.length}
    <section class="box empty">
      <h2>{query || currentKind || listState !== "active" ? "Sin resultados para estos filtros" : "Aún no hay evidencias"}</h2>
      <p>Los hallazgos válidos aparecen aquí como pendientes, junto a las capturas manuales.</p>
      <a class="primary action" href={href({add: "1", evidence: undefined})}>＋ Añadir evidencia</a>
    </section>
  {:else}
    {#if reviewError}<p role="alert" class="error">{reviewError}</p>{/if}
    <div class="cards" aria-busy={loading}>
      {#each cards as card (card.id)}
        <article class="card" class:pending={card.state === "pending"} class:discarded={card.state === "discarded"}>
          <div class="card-top"><span class="eyebrow">{card.id.slice(0, 8)} · {kindName(card.kind)}</span><span class={`badge ${stateClass(card.state)}`}>{states[card.state]}</span></div>
          <h3><a href={href({evidence: card.id, add: undefined})}>{card.title}</a></h3>
          <p class="url">{card.url || card.source || "Procedencia desconocida"}</p>
          <div class="card-foot">
            <span>{card.validation_method ? methods[card.validation_method] : stamp(card.acquired_at)}</span>
            <button type="button" class="counter" aria-describedby={`tools-${card.id}`}>
              {card.tool_count} {card.tool_count === 1 ? "herramienta" : "herramientas"}
              <span class="tooltip" id={`tools-${card.id}`} role="tooltip">{card.tool_names.join(", ") || "Sin herramientas identificadas"}</span>
            </button>
            <span>{card.observation_count} obs. · {card.source_count} fuentes</span>
          </div>
          <div class="card-actions">
            {#if card.state === "pending"}<button type="button" class="primary" disabled={!!reviewing} onclick={() => void quickReview(card, "validated")} aria-label={`Validar ${card.title}`}>Validar</button>
            {:else if card.state === "validated"}<button type="button" disabled={!!reviewing} class="unvalidate" onclick={() => void quickReview(card, "pending")} aria-label={`Desvalidar ${card.title}`}>Desvalidar</button>
            {:else}<button type="button" disabled={!!reviewing} onclick={() => void quickReview(card, "pending")} aria-label={`Restaurar ${card.title}`}>Restaurar</button>{/if}
            {#if card.state !== "discarded"}<button type="button" class="discard" disabled={!!reviewing} onclick={() => void quickReview(card, "discarded")} aria-label={`Descartar ${card.title}`}>Descartar</button>{/if}
          </div>
        </article>
      {/each}
    </div>
  {/if}
</section>

{#if caseId}
  {#key `${caseId}/${effectiveScope}`}
    <EvidenceFormLite {caseId} scope={effectiveScope} bind:open={addOpen} onclose={closeAdd} onsaved={() => { refresh += 1; }} />
  {/key}
  <Modal bind:open={detailOpen} title={detail?.title ?? "Detalle de evidencia"} eyebrow={detail ? `${detail.id.slice(0, 8)} / ${kindName(detail.kind)}` : "Evidencia"} wide onclose={closeDetail}>
    {#if detailError}<p class="error" role="alert">{detailError}</p>
    {:else if detail && detail.id === selected}
      {#key `${caseId}/${effectiveScope}/${detail.id}`}
        <EvidenceDetailLite {caseId} scope={effectiveScope} item={detail} onupdate={update}
          ondelete={() => { refresh += 1; closeDetail(); }} onopen={(id) => { refresh += 1; openEvidence(id); }} />
      {/key}
    {:else}<p role="status">Cargando ficha…</p>{/if}
  </Modal>
{/if}

<style>
  .sticky { margin-bottom: 22px; }
  .sticky .title { margin-bottom: 16px; }
  .filters, .filters form, .modes { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
  .filters form { flex: 1 1 22rem; }
  .filters form label { flex: 1; min-width: 0; }
  .filters input[type=search] { width: 100%; }
  .filters select { min-width: 11rem; margin: 0; }
  .filters input { margin: 0; }
  .sr-label { font-size: 0; }
  .sr-label > :is(input, select) { font-size: 14px; }
  .modes { gap: 0; }
  .modes a { display: inline-flex; align-items: center; min-height: var(--control-h); padding: 10px 16px; border: 1px solid var(--edge); background: var(--soft); color: var(--muted); text-decoration: none; font-weight: 650; font-size: 13px; }
  .modes a + a { border-left: 0; }
  .modes a.current { border-color: var(--a); color: var(--a); background: #e8ff4812; box-shadow: inset 0 -2px var(--a); }
  .action { display: inline-flex; align-items: center; min-height: var(--control-h); padding: 10px 16px; text-decoration: none; }
  .card h3 a { color: var(--text); text-decoration: none; }
  .card h3 a::after { content: ""; position: absolute; inset: 0; }
  .url { color: var(--b); font-size: 12px; line-height: 1.5; overflow-wrap: anywhere; margin: 0; }
  .counter { position: relative; z-index: 1; display: inline-flex; align-items: center; gap: 6px; background: transparent; padding: 0; min-height: 0; border: 0; color: var(--b); cursor: help; font: inherit; }
  .tooltip { position: absolute; visibility: hidden; width: max-content; max-width: 16rem; inset: auto auto calc(100% + .4rem) 50%; transform: translateX(-50%); background: #172231; color: var(--text); border: 1px solid var(--b); padding: .45rem .6rem; overflow-wrap: anywhere; }
  .counter:is(:hover,:focus) .tooltip { visibility: visible; }
  /* The row lets clicks through to the card link; only the buttons themselves capture them. */
  .card-actions { position: relative; z-index: 1; display: flex; gap: 8px; margin-top: 12px; pointer-events: none; }
  .card-actions button { pointer-events: auto; }
  .card-actions .unvalidate { color: var(--warn); border-color: #ffd07866; }
  .card-actions .discard:not(:disabled):hover { color: var(--bad); border-color: var(--bad); background: var(--bad-surface); }
  .card-actions button { min-height: 32px; padding: 6px 12px; font-size: 12px; }
  .error { color: var(--bad); }
  .empty { margin-top: .65rem; }
</style>
