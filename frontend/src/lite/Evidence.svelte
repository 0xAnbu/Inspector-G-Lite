<script lang="ts">
  import Modal from "../components/ui/Modal.svelte";
  import { request, type Scope } from "./api";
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
    <header class="evidence-title">
      <div>
        <p class="eyebrow">02 / Corroboración</p>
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
        <label>Ámbito de evidencia
          <select value={effectiveScope} onchange={(event) => go({scope: event.currentTarget.value === scope ? undefined : event.currentTarget.value, evidence: undefined})}>
            <option value="people">Personas</option><option value="companies">Empresas</option>
          </select>
        </label>
        {#if !graph}
          <form onsubmit={(event) => { event.preventDefault(); go({q: search.trim(), evidence: undefined}); }}>
            <label>Buscar evidencias
              <input type="search" bind:value={search} placeholder="Título, URL, fuente o herramienta…" />
            </label>
            <button type="submit">Buscar</button>
          </form>
          <label>Estado de evidencia
            <select value={listState} onchange={(event) => go({state: event.currentTarget.value === "active" ? undefined : event.currentTarget.value, evidence: undefined})}>
              <option value="active">Activas</option>
              {#each Object.entries(states) as [id, label] (id)}<option value={id}>{label}</option>{/each}
              <option value="all">Todos los estados</option>
            </select>
          </label>
          <label>Tipo de evidencia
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
  .evidence-title { display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: .75rem; }
  .evidence-title :is(h1,p) { margin-block: .35rem; }
  .sticky { position: sticky; top: 0; z-index: 1; padding-block: .65rem; background: var(--bg); }
  .filters, .filters form, .modes, .card-top, .card-foot { display: flex; flex-wrap: wrap; align-items: end; gap: .65rem; }
  .filters { padding-block: .6rem; }
  .filters label { display: grid; gap: .3rem; }
  .modes a, .action { display: inline-flex; align-items: center; padding: .55rem .85rem; border: 1px solid var(--line); border-radius: 8px; text-decoration: none; }
  .modes a.current { border-color: var(--a); color: var(--a); font-weight: 700; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 21rem), 1fr)); gap: .8rem; }
  .card { position: relative; border: 1px solid var(--line); border-left: 3px solid var(--ok); background: var(--panel); border-radius: 13px; padding: 1rem; }
  .card:hover, .card:focus-within { border-color: var(--a); }
  .card.pending { border-left-color: var(--warn); }
  .card.discarded { border-left-color: var(--bad); }
  .card h3 { margin: .65rem 0 .4rem; overflow-wrap: anywhere; }
  .card h3 a { color: var(--text); text-decoration: none; }
  .card h3 a::after { content: ""; position: absolute; inset: 0; }
  .card-top, .card-foot { justify-content: space-between; align-items: center; }
  .card-foot { color: var(--muted); font-size: .88rem; }
  .url { color: var(--a); overflow-wrap: anywhere; }
  .counter { position: relative; z-index: 1; background: transparent; padding: 0; min-height: 0; border: 0; border-bottom: 1px dashed currentColor; color: inherit; cursor: help; font: inherit; }
  .tooltip { position: absolute; visibility: hidden; width: max-content; max-width: 16rem; inset: auto auto calc(100% + .4rem) 50%; transform: translateX(-50%); background: var(--control); color: var(--text); border: 1px solid var(--line); border-radius: 7px; padding: .45rem .6rem; overflow-wrap: anywhere; }
  .counter:is(:hover,:focus) .tooltip { visibility: visible; }
  .error { color: var(--bad); }
  .empty { margin-top: .65rem; }
</style>
