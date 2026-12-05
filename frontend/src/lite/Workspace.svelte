<script lang="ts">
  import { onMount } from "svelte";
  import Modal from "../components/ui/Modal.svelte";
  import { json, request, type Case, type Scope } from "./api";
  import Investigate from "./Investigate.svelte";
  import Evidence from "./Evidence.svelte";
  import Reports from "./Reports.svelte";
  import Tools from "./Tools.svelte";
  import Methodology from "./Methodology.svelte";
  import Settings from "./Settings.svelte";
  import ConfirmHost from "./ConfirmHost.svelte";
  import { confirmAction } from "./confirm.svelte";

  const groups = [
    { name: "Investigación", links: [
      ["investigar", "Investigar", "M12 3v4M12 17v4M3 12h4M17 12h4M12 8a4 4 0 1 1 0 8a4 4 0 1 1 0-8"],
      ["evidencias", "Evidencias", "M3 7h6l2 2h10v11H3z M8 14l3 3 5-5"],
      ["informes", "Informes", "M5 3h10l4 4v14H5z M14 3v5h5 M8 12h8 M8 16h8"],
    ] },
    { name: "Recursos", links: [
      ["herramientas", "Herramientas", "M12 3l9 9-9 9-9-9z M12 8l4 4-4 4-4-4z"],
      ["metodologia", "Metodología", "M6 4v16 M18 4v4 M18 8c0 5-12 3-12 8"],
    ] },
    { name: "Sistema", links: [["configuracion", "Configuración", "M4 6h16M4 12h16M4 18h16M8 4v4M16 10v4M10 16v4"]] },
  ];
  const views = new Set(groups.flatMap(group => group.links.map(link => link[0])));
  function readView() {
    const view = location.hash.slice(2).split("?")[0];
    return views.has(view) ? view : "investigar";
  }
  let view = $state(readView());
  let cases = $state<Case[]>([]);
  let caseId = $state<string>();
  let scope = $state<Scope>("people");
  let loading = $state(true);
  let error = $state("");
  let modal = $state(false);
  let action = $state<"new" | "edit" | "delete">("new");
  let name = $state("");
  let description = $state("");
  let notes = $state("");
  let initial = $state<Scope>("people");
  let saving = $state(false);
  let modalError = $state("");
  let active = $derived(cases.find(item => item.id === caseId));
  let origin = "";

  async function load(keepScope = false) {
    try {
      const context = await request<{ cases: Case[]; active_id: string | null }>("/api/cases");
      cases = context.cases;
      const next = context.active_id ?? undefined;
      if (!keepScope || caseId !== next) scope = context.cases.find(item => item.id === next)?.scope ?? "people";
      caseId = next;
      error = "";
    } catch (e) { error = (e as Error).message; }
    finally { loading = false; }
  }

  onMount(() => { void load(); });

  function navigate() {
    const next = readView();
    if (next !== view) window.scrollTo(0, 0);
    view = next;
  }

  async function switchCase(id: string) {
    if (!id || id === caseId) return;
    try {
      await request("/api/active-case", json({ id }, "PUT"));
      await load();
    } catch (e) { error = (e as Error).message; }
  }

  function openCase(mode: typeof action) {
    action = mode;
    name = mode === "new" ? "" : active?.name ?? "";
    description = mode === "new" ? "" : active?.description ?? "";
    notes = mode === "new" ? "" : active?.notes ?? "";
    initial = scope;
    origin = JSON.stringify([name, description, notes, initial]);
    modalError = "";
    modal = true;
  }

  async function mayClose() {
    if (saving) return false;
    return action === "delete" || origin === JSON.stringify([name, description, notes, initial]) ||
      await confirmAction("Hay cambios sin guardar en el expediente.", { title: "¿Descartar cambios?", confirm: "Descartar" });
  }

  async function saveCase(event: SubmitEvent) {
    event.preventDefault();
    if (saving) return;
    saving = true;
    modalError = "";
    try {
      if (action === "delete") {
        await request(`/api/cases/${caseId}?confirm=true`, { method: "DELETE" });
      } else if (action === "edit") {
        await request(`/api/cases/${caseId}`, json({ name, description, notes }, "PATCH"));
      } else {
        await request("/api/cases", json({ name, description, scope: initial }));
      }
      modal = false;
      await load(action === "edit");
    } catch (e) { modalError = (e as Error).message; }
    finally { saving = false; }
  }
</script>

<svelte:window onhashchange={navigate} />
<div class="lite-shell">
  <nav class="lite-side" aria-label="Menú principal">
    <a class="lite-skip" href="#contenido">Ir al contenido</a>
    <a class="lite-logo" href="#/investigar"><b aria-hidden="true">◈</b> <span>Inspector-G</span></a>
    <div class="small eyebrow lite-tagline">ESPACIO DE INVESTIGACIÓN</div>
    {#each groups as group (group.name)}
      <div class="eyebrow lite-group">{group.name}</div>
      {#each group.links as [link, label, icon] (link)}
        <a class="lite-nav" href={'#/' + link} aria-current={view === link ? "page" : undefined}>
          <svg width="20" height="20" viewBox="0 0 24 24" stroke="currentColor" fill="none"
            stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d={icon}/></svg>
          {label}
        </a>
      {/each}
    {/each}
    <div class="lite-foot small">Aplicación local · datos en este equipo</div>
  </nav>
  <div class="lite-work">
    <header class="lite-top">
      <div class="row">
        <label class="eyebrow" for="case-select">EXPEDIENTE /</label>
        <select id="case-select" aria-label="Expediente activo" value={caseId ?? ""}
          onchange={event => void switchCase(event.currentTarget.value)}>
          {#if !cases.length}<option value="">Sin expediente</option>{/if}
          {#each cases as item (item.id)}<option value={item.id}>{item.name}</option>{/each}
        </select>
        <button class="primary" type="button" onclick={() => openCase("new")}>＋ Añadir caso</button>
        {#if active}<button type="button" onclick={() => openCase("edit")}>Gestionar</button>{/if}
      </div>
      <select class="lite-scope" aria-label="Ámbito" bind:value={scope}>
        <option value="people">Persona</option><option value="companies">Empresa</option>
      </select>
    </header>
    <main id="contenido" tabindex="-1">
      {#if error}<p role="alert" class="notice error">{error}</p>{/if}
      {#if loading}<p role="status">Cargando expedientes…</p>
      {:else if view === "configuracion"}<Settings {caseId} onrestore={() => load()}/>
      {:else if view === "herramientas"}<Tools {caseId} {scope}/>
      {:else if view === "metodologia"}<Methodology {caseId} {scope}/>
      {:else if view === "informes"}<Reports {caseId} {scope}/>
      {:else if view === "evidencias"}<Evidence {caseId} {scope}/>
      {:else}<Investigate {caseId} {scope} name={active?.name} />{/if}
    </main>
  </div>
</div>

<Modal bind:open={modal} title={action === "new" ? "Nuevo expediente" : action === "edit" ? "Gestionar expediente" : "Eliminar expediente"}
  eyebrow="Expediente" {mayClose}>
  <form onsubmit={saveCase}>
    {#if modalError}<p role="alert">{modalError}</p>{/if}
    {#if action === "delete"}
      <p>Se eliminará definitivamente «{active?.name}» y sus datos. Cancela primero las ejecuciones activas.</p>
    {:else}
      <label class="field">Nombre<input bind:value={name} maxlength="160" required /></label>
      {#if action === "new"}<label class="field">Ámbito inicial<select bind:value={initial}><option value="people">Persona</option><option value="companies">Empresa</option></select></label>{/if}
      <label class="field">Descripción (opcional)<textarea bind:value={description} maxlength="8000"></textarea></label>
      {#if action === "edit"}<label class="field">Notas del expediente<textarea bind:value={notes} maxlength="100000"></textarea></label>{/if}
    {/if}
    <div class="row lite-footer">
      <button type="button" onclick={async () => { if (await mayClose()) modal = false; }}>Cancelar</button>
      {#if action === "edit"}<button class="danger" type="button" onclick={async () => { if (await mayClose()) { action = "delete"; modalError = ""; } }}>Eliminar…</button>{/if}
      <button class:primary={action !== "delete"} class:danger={action === "delete"} disabled={saving}>
        {action === "new" ? "Crear expediente" : action === "edit" ? "Guardar" : "Eliminar definitivamente"}
      </button>
    </div>
  </form>
</Modal>
<ConfirmHost />

<style>
  .lite-shell { display: grid; grid-template-columns: 224px minmax(0, 1fr); min-height: 100dvh; }
  .lite-side { height: 100dvh; position: sticky; top: 0; overflow: auto; display: flex; flex-direction: column; padding: 27px 14px 18px; background: var(--side-bg); border-right: 1px solid var(--line); box-shadow: var(--side-edge); }
  .lite-logo { color: var(--text); font: 800 21px/1.2 var(--font-mono); letter-spacing: -1.6px; display: flex; align-items: center; gap: 8px; padding: 4px 5px 5px; text-decoration: none; }
  .lite-logo b { display: grid; place-items: center; width: 32px; height: 32px; color: var(--a); font-size: 25px; background: var(--a-tint); border: 1px solid var(--a-line-strong); clip-path: var(--cut-button); }
  .lite-tagline { padding: 0 5px; font-size: 9px; letter-spacing: 1.6px; margin: 14px 0 10px; }
  .lite-group { padding: 16px 10px 6px; color: #8e9db5; font-size: 10px; letter-spacing: 2px; }
  .lite-group::before { content: '// '; color: var(--pink); }
  .lite-nav { color: var(--muted); display: flex; align-items: center; gap: 12px; min-height: 46px; padding: 10px 11px; border: 1px solid transparent; margin: 3px 0; text-decoration: none; font-weight: 650; }
  .lite-nav[aria-current] { background: var(--nav-active); color: var(--a); border-color: var(--a-line); border-left: 3px solid var(--a); padding-left: 9px; }
  .lite-nav:hover { color: var(--b); border-color: var(--line); }
  .lite-foot { margin-top: auto; border-top: 1px solid var(--line); padding: 14px 8px 0; }
  .lite-skip { position: absolute; transform: translateX(-120%); }
  .lite-skip:focus { position: static; transform: none; }
  .lite-work { min-width: 0; }
  .lite-top { display: flex; justify-content: space-between; align-items: center; gap: 16px; height: 67px; padding: 0 28px; background: var(--header-bg); box-shadow: var(--header-edge); border-bottom: 1px solid var(--line); }
  .lite-top .row { flex-wrap: nowrap; }
  .lite-top select, .lite-top button { min-height: 36px; height: 36px; margin: 0; padding-block: 6px; font-size: 12px; }
  .lite-top #case-select { width: clamp(150px, 23vw, 350px); }
  .lite-scope { width: 122px; }
  main { max-width: 1600px; min-width: 0; padding: 30px 28px 60px; }
  main :global([id]) { scroll-margin-top: 5rem; }
  .lite-footer { display: flex; justify-content: end; padding-top: 14px; border-top: 1px solid var(--line); }
  @media (max-width: 1050px) { .lite-shell { grid-template-columns: 185px minmax(0, 1fr); } .lite-top { height: auto; min-height: 67px; flex-wrap: wrap; padding: 10px 14px; } .lite-top .row { flex-wrap: wrap; } }
  @media (max-width: 650px) { .lite-shell { grid-template-columns: minmax(0, 1fr); } .lite-side { height: auto; position: static; } main { padding-inline: 14px; } }
  @media print { .lite-top, .lite-side { display: none; } .lite-shell { display: block; } main { padding: 0; } }
</style>
