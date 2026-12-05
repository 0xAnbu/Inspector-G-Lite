<script lang="ts">
  import { confirmAction } from "./confirm.svelte";
  import cytoscape from "cytoscape";
  import { untrack } from "svelte";
  import { request, json, type Scope } from "./api";
  import { describe, evidencePath, graphKinds, kindName, states, type EvidenceRow } from "./evidence";
  import EvidenceFormLite from "./EvidenceFormLite.svelte";

  type GraphState = keyof typeof states | "conflict" | "unsupported";
  type Element = {id: string; kind: string; label: string; state: GraphState; manual: boolean; hidden: boolean;
                  review: boolean; support_ids: string[]; position?: {x: number; y: number}; member_ids?: string[];
                  source_id?: string; target_id?: string; original_source_id?: string; original_target_id?: string};
  type View = {nodes: Element[]; edges: Element[]; orphaned: {id: string; label: string | null; kind: string | null}[]};
  type Operation = "new-node" | "new-edge" | "group" | "edit";
  const graphStates: Record<GraphState, string> = {...states, conflict: "En conflicto", unsupported: "Sin soporte"};
  const colors: Record<GraphState, string> = {pending: "warn", validated: "ok", discarded: "muted", conflict: "bad", unsupported: "muted"};
  const lines: Record<GraphState, "solid" | "dashed" | "dotted"> = {pending: "dashed", validated: "solid", discarded: "dotted", conflict: "dotted", unsupported: "dashed"};
  const shapes: Record<string, cytoscape.Css.NodeShape> = {
    evidence: "round-rectangle", resource: "round-tag", profile: "ellipse", url: "barrel", alias: "ellipse",
    person: "hexagon", company: "rectangle", email: "tag", phone: "diamond", domain: "barrel",
    ip: "hexagon", location: "triangle", document: "cut-rectangle", group: "octagon",
  };
  let { caseId, scope, refresh, evidenceHref, onnew }: {
    caseId: string; scope: Scope; refresh: number; evidenceHref: (id: string) => string; onnew: () => void;
  } = $props();
  let canvas = $state<HTMLDivElement>();
  let cy = $state.raw<cytoscape.Core | null>(null);
  let view = $state.raw<View | null>(null);
  let evidence = $state.raw<EvidenceRow[]>([]);
  let query = $state("");
  let kindFilter = $state("");
  let stateFilter = $state("");
  let showDiscarded = $state(false);
  let showHidden = $state(false);
  let selectedId = $state("");
  let form = $state<Operation | null>(null);
  let draftLabel = $state("");
  let draftKind = $state<string>("resource");
  let source = $state("");
  let target = $state("");
  let supports = $state<string[]>([]);
  let members = $state<string[]>([]);
  let addingEvidence = $state(false);
  let error = $state("");
  let busy = $state(false);
  let revision = $state(0);
  let forceLayout = false;
  let caseName = $state("Expediente");
  // Visual root only (never persisted): the case at the centre, its evidences radiating from it.
  const ROOT = "__case";

  const allNodes = $derived(view?.nodes ?? []);
  const allEdges = $derived(view?.edges ?? []);
  const selected = $derived([...allNodes, ...allEdges].find(item => item.id === selectedId));
  const choices = $derived(allNodes.filter(item => item.kind !== "group" && !item.hidden && item.state !== "discarded" && item.state !== "unsupported"));
  const normalized = (value: string) => value.normalize("NFD").replace(/\p{M}/gu, "").toLocaleLowerCase("es");
  const match = $derived(normalized(query.trim()));
  const nodeHits = $derived(new Set(allNodes.filter(node => (!kindFilter || node.kind === kindFilter) &&
    (!stateFilter || node.state === stateFilter) && (!match || normalized(node.label).includes(match))).map(node => node.id)));
  const visibleEdges = $derived(allEdges.filter(edge => (!stateFilter || edge.state === stateFilter) &&
    (!kindFilter || nodeHits.has(edge.source_id ?? "") || nodeHits.has(edge.target_id ?? "")) &&
    (!match || normalized(edge.label).includes(match) || nodeHits.has(edge.source_id ?? "") || nodeHits.has(edge.target_id ?? ""))));
  const visibleNodes = $derived.by(() => {
    const endpoints = new Set(visibleEdges.flatMap(edge => [edge.source_id, edge.target_id]));
    return allNodes.filter(node => nodeHits.has(node.id) || endpoints.has(node.id));
  });
  const path = (suffix = "", filters: Record<string,string> = {}) =>
    `/api/cases/${encodeURIComponent(caseId)}/graph${suffix}?${new URLSearchParams({scope,...filters})}`;
  const elementPath = (id: string) => path("/elements/" + encodeURIComponent(id));
  const titleOf = (id: string) => evidence.find(row => row.id === id)?.title ?? id.slice(0, 8);
  const nodeTitle = (id?: string) => allNodes.find(row => row.id === id)?.label ?? "Nodo no disponible";

  $effect(() => {
    if (!canvas) return;
    const token = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(`--${name}`).trim();
    const style: cytoscape.StylesheetJson = [
      {selector: "node", style: {label: "data(label)", "background-color": token("line"), color: token("text"),
        "font-size": 11, "text-valign": "bottom", "text-margin-y": 5, "text-wrap": "wrap", "text-max-width": "145px",
        "text-background-color": token("control"), "text-background-opacity": 1}},
      {selector: "edge", style: {label: "data(label)", width: 2, "curve-style": "bezier", "target-arrow-shape": "triangle",
        "text-rotation": "autorotate", "font-size": 10, color: token("text"), "text-background-color": token("control"),
        "text-background-opacity": 1}},
      ...Object.entries(shapes).map(([kind, shape]) => ({selector: `node[kind = "${kind}"]`, style: {shape}})),
      ...Object.entries(lines).map(([state, pattern]) => ({selector: `edge[state = "${state}"]`, style: {
        "line-style": pattern, "line-color": token(colors[state as GraphState]), "target-arrow-color": token(colors[state as GraphState]),
      }})),
      {selector: `node[id = "${ROOT}"]`, style: {shape: "octagon", width: 54, height: 54, "background-color": token("a"),
        color: token("a"), "font-size": 13, "font-weight": "bold", "border-width": 3, "border-color": token("b")}},
      {selector: "edge.root", style: {width: 1.5, "line-color": token("edge"), "target-arrow-color": token("edge"), "line-style": "solid"}},
      {selector: ":selected", style: {"overlay-color": token("a"), "overlay-opacity": .3, "overlay-padding": 7}},
      {selector: ".excluded", style: {display: "none"}},
    ];
    const instance = cytoscape({container: canvas, style, layout: {name: "preset"}, selectionType: "single", minZoom: .15, maxZoom: 4});
    instance.on("tap", (event) => select(event.target === instance || event.target.id() === ROOT || event.target.hasClass?.("root") ? "" : event.target.id()));
    instance.on("dragfree", "node", (event) => {
      if (event.target.id() === ROOT) return;
      const position = event.target.position();
      request(elementPath(event.target.id()), json({position}, "PATCH")).catch((reason) => {
        error = describe(reason);
        revision += 1;
      });
    });
    cy = instance;
    return () => { instance.destroy(); cy = null; };
  });

  $effect(() => {
    const id = caseId;
    const activeScope = scope;
    const filters = {show_discarded: String(showDiscarded), show_hidden: String(showHidden)};
    void refresh;
    void revision;
    const controller = new AbortController();
    const init = {signal: controller.signal};
    Promise.all([request<View>(path("", filters), init), request<EvidenceRow[]>(evidencePath(id, activeScope, "", {state: "all"}), init),
      request<{ name: string }>(`/api/cases/${encodeURIComponent(id)}`, init)])
      .then(([graph, rows, current]) => { if (!controller.signal.aborted) { view = graph; evidence = rows; caseName = current.name; } })
      .catch(reason => { if (!controller.signal.aborted) error = describe(reason); });
    return () => controller.abort();
  });

  $effect(() => {
    if (!cy || !view) return;
    const instance = cy;
    const nodes = view.nodes;
    const endpoints = new Set(nodes.map(n => n.id));
    const edges = view.edges.filter(e => endpoints.has(e.source_id ?? "") && endpoints.has(e.target_id ?? ""));
    const stored = new Map<string, cytoscape.Position>();
    const kept = new Map<string, cytoscape.Position>();
    const reset = forceLayout;
    forceLayout = false;
    const initial = instance.nodes().empty();
    if (!reset) instance.nodes().forEach(n => { kept.set(n.id(), n.position()); });
    instance.elements().remove();
    instance.add([
      ...nodes.map(node => {
        if (node.position) stored.set(node.id, node.position);
        return {group: "nodes" as const, data: {id: node.id, label: node.label, kind: node.kind}};
      }),
      ...edges.map(edge => ({group: "edges" as const, data: {id: edge.id, source: edge.source_id, target: edge.target_id,
        state: edge.state, label: edge.state === "validated" ? edge.label : `${edge.label} · ${graphStates[edge.state]}`}})),
    ]);
    if (nodes.length) {
      instance.add([{group: "nodes", data: {id: ROOT, label: caseName}},
        ...nodes.filter(node => node.kind === "evidence").map(node => ({group: "edges" as const, classes: "root",
          data: {id: `${ROOT}:${node.id}`, source: ROOT, target: node.id, label: ""}}))]);
      instance.layout({name: "breadthfirst", directed: true, roots: [ROOT], circle: true, padding: 28, spacingFactor: 1.2, fit: false}).run();
      instance.nodes().forEach(n => {
        const position = stored.get(n.id()) ?? kept.get(n.id());
        if (position) n.position(position);
      });
      if (initial || reset) instance.fit(undefined, 34);
    }
    if (untrack(() => selectedId)) instance.getElementById(untrack(() => selectedId)).select();
  });

  $effect(() => {
    const instance = cy;
    if (!instance || !view) return;
    const visible = new Set([...visibleNodes, ...visibleEdges].map(item => item.id));
    instance.batch(() => instance.elements().forEach(item => {
      const linked = item.id() === ROOT || item.hasClass("root") && visible.has(item.data("target"));
      item.toggleClass("excluded", !linked && !visible.has(item.id()));
    }));
  });

  function select(id: string) {
    selectedId = id;
    cy?.elements().unselect();
    if (id) cy?.getElementById(id).select();
  }

  function start(operation: Operation) {
    form = operation;
    draftLabel = operation === "edit" ? selected?.label ?? "" : "";
    draftKind = operation === "edit" ? selected?.kind ?? "resource" : "resource";
    source = operation === "edit" ? selected?.original_source_id ?? selected?.source_id ?? "" : "";
    target = operation === "edit" ? selected?.original_target_id ?? selected?.target_id ?? "" : "";
    supports = operation === "edit" ? (selected?.support_ids ?? []).filter(id => evidence.some(row => row.id === id && row.state !== "discarded")) : [];
    members = [];
    error = "";
  }

  async function change(action: () => Promise<unknown>, after?: () => void) {
    if (busy) return;
    busy = true;
    error = "";
    try {
      await action();
      after?.();
      revision += 1;
    } catch (reason) {
      error = describe(reason);
    } finally {
      busy = false;
    }
  }

  function save() {
    const edited = form === "edit" ? selected : undefined;
    if (form === "edit" && !edited) return;
    const label = draftLabel.trim();
    if (!label) return;
    const endpoint = edited ? elementPath(edited.id) : path(form === "new-node" ? "/nodes" : form === "new-edge" ? "/edges" : "/groups");
    const payload: Record<string, unknown> = {label};
    if (form === "group") payload.member_ids = members;
    if (form === "new-node" || (edited && !edited.source_id && edited.kind !== "group")) payload.kind = draftKind;
    if (form === "new-edge" || (edited?.manual && edited.source_id)) Object.assign(payload, {source_id: source, target_id: target});
    if (form === "new-node" || form === "new-edge" || (edited?.manual && edited.kind !== "group")) payload.support_ids = supports;
    void change(async () => {
      const result = await request<{id: string}>(endpoint, json(payload, edited ? "PATCH" : "POST"));
      selectedId = result.id;
    }, () => { form = null; });
  }

  function hide(item: Element) {
    void change(() => request(elementPath(item.id), json({hidden: !item.hidden}, "PATCH")));
  }
  async function remove(item: Element) {
    const prompt = item.kind === "group" ? "¿Separar este grupo? No se borrarán los elementos de origen." : "¿Eliminar este elemento manual?";
    if (!await confirmAction(prompt)) return;
    void change(() => request<void>(item.kind === "group" ? path("/groups/" + encodeURIComponent(item.id)) : elementPath(item.id), {method: "DELETE"}),
      () => { select(""); form = null; });
  }
  async function layout() {
    if (allNodes.some(node => node.position) && !await confirmAction("El diseño automático elimina las posiciones manuales. ¿Continuar?")) return;
    void change(() => request<void>(path("/layout"), json({confirm: true})), () => { forceLayout = true; });
  }

  function createdEvidence(id: string) {
    supports = [...supports, id];
    onnew();
  }

  let showSupports = $derived(form === "new-node" || form === "new-edge" || (form === "edit" && selected?.manual && selected.kind !== "group"));
  let showEndpoints = $derived(form === "new-edge" || (form === "edit" && selected?.manual && !!selected.source_id));
</script>

<section aria-labelledby="graph-title" class="graph">
  <div class="toolbar">
    <h2 id="graph-title">Grafo de relaciones</h2>
    <button type="button" onclick={() => start("new-node")}>Añadir nodo</button>
    <button type="button" onclick={() => start("new-edge")} disabled={choices.length < 2}>Añadir relación</button>
    <button type="button" onclick={() => start("group")} disabled={choices.length < 2}>Agrupar nodos</button>
  </div>
  <div class="toolbar filters">
    <label>Buscar en el grafo <input type="search" bind:value={query} /></label>
    <label>Tipo de nodo <select bind:value={kindFilter}><option value="">Todos</option>
      {#each [...graphKinds, "group"] as kind (kind)}<option value={kind}>{kindName(kind)}</option>{/each}
    </select></label>
    <label>Estado del grafo <select bind:value={stateFilter}><option value="">Todos</option>
      {#each Object.entries(graphStates) as [id, label] (id)}<option value={id}>{label}</option>{/each}
    </select></label>
    <label class="choice"><input type="checkbox" bind:checked={showDiscarded} /> Mostrar descartadas</label>
    <label class="choice"><input type="checkbox" bind:checked={showHidden} /> Mostrar ocultos y sin soporte</label>
  </div>
  <div class="toolbar zoom" aria-label="Controles del grafo">
    <button type="button" aria-label="Acercar" onclick={() => cy?.zoom(Math.min(4, cy.zoom() * 1.25))}>＋</button>
    <button type="button" aria-label="Alejar" onclick={() => cy?.zoom(Math.max(.15, cy.zoom() / 1.25))}>−</button>
    <button type="button" onclick={() => cy?.fit(cy.elements(":visible"), 34)}>Ajustar</button>
    <button type="button" onclick={layout} disabled={busy || !allNodes.length}>Diseño automático</button>
    <span>Arrastra para mover y desplazar. Trazo sólido: validada; discontinuo: pendiente; punteado: conflicto o descartada.</span>
  </div>
  {#if error}<p role="alert" class="error">{error}</p>{/if}
  <div class="workspace">
    <div class="canvas" bind:this={canvas} aria-hidden="true"></div>
    <aside class="box sidebar" aria-label="Elementos del grafo">
      <div class="sidebar-scroll">
      {#if !view}<p role="status">Cargando grafo…</p>
      {:else if !visibleNodes.length}<p>No hay nodos con estos filtros.</p>{/if}
      {#if selected}
        <section class="selection" aria-label="Elemento seleccionado">
          <h3>{selected.label}</h3>
          {#if selected.source_id}<p>{nodeTitle(selected.source_id)} → {nodeTitle(selected.target_id)}</p>{:else}<p>{kindName(selected.kind)}</p>{/if}
          <p>{graphStates[selected.state]}{selected.manual ? " · Manual" : " · Automático"}{selected.hidden ? " · Oculto" : ""}</p>
          {#if selected.review}<p role="status">Revisa el soporte o los miembros tras los cambios en las evidencias.</p>{/if}
          <h4>Evidencias de soporte</h4>
          {#if selected.support_ids.length}
            <ul>{#each selected.support_ids as id (id)}<li><a href={evidenceHref(id)}>{titleOf(id)}</a></li>{/each}</ul>
          {:else}<p>Sin soporte activo.</p>{/if}
          <div class="toolbar">
            <button type="button" onclick={() => start("edit")}>Editar</button>
            <button type="button" onclick={() => hide(selected!)}>{selected.hidden ? "Restaurar" : "Ocultar"}</button>
            {#if selected.manual}<button type="button" onclick={() => remove(selected!)}>{selected.kind === "group" ? "Separar grupo" : "Eliminar elemento"}</button>{/if}
          </div>
        </section>
      {/if}
      <details open><summary>Nodos ({visibleNodes.length})</summary>
        <ul>{#each visibleNodes as node (node.id)}<li><button type="button" title={node.label} aria-pressed={selectedId === node.id} onclick={() => select(node.id)}>{node.label} · {kindName(node.kind)}{node.hidden ? " · Oculto" : ""}</button></li>{/each}</ul>
      </details>
      <details open><summary>Relaciones ({visibleEdges.length})</summary>
        <ul>{#each visibleEdges as edge (edge.id)}<li><button type="button" title={edge.label} aria-pressed={selectedId === edge.id} onclick={() => select(edge.id)}>{edge.label} · {graphStates[edge.state]}{edge.hidden ? " · Oculta" : ""}</button></li>{/each}</ul>
      </details>
      </div>
    </aside>
  </div>
  {#if view?.orphaned.length}
    <details class="box">
      <summary>Correcciones sin correspondencia ({view.orphaned.length})</summary>
      <p>El elemento original ya no existe o no se puede identificar de forma inequívoca. No se aplica esta corrección a otro elemento.</p>
      <ul>{#each view.orphaned as old (old.id)}<li>{old.label || old.id.slice(0, 16)}
        <button type="button" onclick={async () => { if (await confirmAction("¿Eliminar esta corrección huérfana?")) void change(() => request<void>(elementPath(old.id), {method: "DELETE"})); }}>Eliminar corrección</button>
      </li>{/each}</ul>
    </details>
  {/if}

  {#if form}
    <form class="box editor" onsubmit={(event) => { event.preventDefault(); save(); }}>
      <h3>{form === "new-node" ? "Añadir nodo" : form === "new-edge" ? "Añadir relación" : form === "group" ? "Agrupar nodos explícitamente" : "Editar elemento"}</h3>
      <label>Etiqueta <input type="text" bind:value={draftLabel} maxlength="300" required /></label>
      {#if form === "new-node" || (form === "edit" && selected && !selected.source_id && selected.kind !== "group")}
        <label>Tipo <select bind:value={draftKind}>
          {#each graphKinds as kind (kind)}<option value={kind}>{kindName(kind)}</option>{/each}
        </select></label>
      {/if}
      {#if showEndpoints}
        <label>Nodo de origen <select bind:value={source} required><option value="">Selecciona origen</option>
          {#each choices as choice (choice.id)}<option value={choice.id}>{choice.label} · {kindName(choice.kind)}</option>{/each}
        </select></label>
        <label>Nodo de destino <select bind:value={target} required><option value="">Selecciona destino</option>
          {#each choices.filter(choice => choice.id !== source) as choice (choice.id)}<option value={choice.id}>{choice.label} · {kindName(choice.kind)}</option>{/each}
        </select></label>
      {/if}
      {#if showSupports}
        <fieldset><legend>Evidencias de soporte</legend>
          <p>La edición manual no valida una afirmación.</p>
          {#each evidence.filter(row => row.state !== "discarded") as row (row.id)}
            <label class="choice"><input type="checkbox" value={row.id} bind:group={supports} /> {row.title} · {states[row.state]}</label>
          {/each}
          <button type="button" onclick={() => (addingEvidence = true)}>Añadir evidencia pendiente</button>
        </fieldset>
      {/if}
      {#if form === "group"}
        <fieldset><legend>Nodos del grupo</legend>
          <p>La agrupación visual es reversible y no afirma identidad ni propiedad.</p>
          {#each choices as choice (choice.id)}<label class="choice"><input type="checkbox" value={choice.id} bind:group={members} /> {choice.label} · {kindName(choice.kind)}</label>{/each}
        </fieldset>
      {/if}
      <div class="toolbar">
        <button type="submit" class="primary" disabled={busy || (showSupports && !supports.length) || (form === "group" && members.length < 2)}>Guardar</button>
        <button type="button" onclick={() => (form = null)}>Cancelar</button>
      </div>
    </form>
  {/if}
</section>

<EvidenceFormLite {caseId} {scope} bind:open={addingEvidence} onsaved={createdEvidence} />

<style>
  .graph { display: grid; gap: .75rem; }
  .toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; }
  .toolbar h2 { margin-right: auto; }
  .filters label, .editor, .editor label:not(.choice) { display: grid; gap: .4rem; }
  .filters label.choice, .choice { display: flex; align-items: center; gap: .45rem; }
  /* Fixed-height workspace: the sidebar frame stays intact and only its inner list scrolls. */
  .workspace { display: grid; grid-template-columns: minmax(0, 1fr) minmax(12rem, 22rem); gap: .75rem; height: min(36rem, 75vh); }
  .canvas { min-height: 0; border: 1px solid var(--line); border-radius: 12px; background: var(--control); }
  .sidebar { display: flex; flex-direction: column; min-height: 0; overflow: hidden; padding-right: 8px; }
  .sidebar-scroll { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; padding-right: 10px; scrollbar-width: thin; }
  .sidebar .selection { margin-bottom: 1rem; overflow-wrap: anywhere; }
  .sidebar-scroll details ul { list-style: none; padding: 0; margin: .4rem 0 .8rem; }
  .sidebar-scroll details li { margin-block: 3px; }
  .sidebar-scroll details li button { display: block; width: 100%; min-height: 0; padding: 6px 9px; font-size: 12px; font-weight: 600; text-align: left;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; letter-spacing: normal; }
  .error { color: var(--bad); }
  .zoom span { color: var(--muted); font-size: .85rem; }
  summary { cursor: pointer; }
  li { margin-block: .35rem; }
  @media (max-width: 760px) { .workspace { grid-template-columns: 1fr; height: auto; } .canvas { height: 24rem; } .sidebar { max-height: 24rem; } }
</style>
