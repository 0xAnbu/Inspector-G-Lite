<script lang="ts">
  import { onMount } from "svelte";
  import { fetchLocal, request } from "./api";
  import KnowledgeCatalogControls from "./KnowledgeCatalogControls.svelte";
  import Modal from "../components/ui/Modal.svelte";

  type Engine = { id: string; name: string; version: string | null; pin: string; available: boolean; reason: string | null };
  type Health = { sqlite: string; data_dir: string; free_bytes: number; storage_writable: boolean; catalog_error: string | null; platform: string };
  let { caseId, onrestore }: { caseId?: string; onrestore: () => void | Promise<void> } = $props();

  let engines = $state<Engine[]>([]);
  let isolation = $state<string | null>(null);
  let health = $state<Health>();
  let error = $state("");
  let message = $state("");
  let pending = $state<{ kind: "case" | "restore"; file: File; review: Record<string, any> & { token: string; collision?: boolean } }>();
  let confirming = $state(false);
  let strategy = $state<"reject" | "copy" | "replace">("reject");
  let busy = $state(false);
  type Secrets = { h8mail: Record<string, boolean>; ghunt: { configured: boolean } };
  let secrets = $state<Secrets>();
  let keyValues = $state<Record<string, string>>({});
  let ghuntMethod = $state("companion");
  let ghuntSecret = $state("");
  const KEY_LABELS: Record<string, string> = {
    hibp: "Have I Been Pwned", hunterio: "Hunter.io", emailrep: "EmailRep", intelx_key: "Intelligence X",
    snusbase_token: "Snusbase (token)", snusbase_url: "Snusbase (URL)", dehashed_email: "DeHashed (correo)",
    dehashed_key: "DeHashed (clave)", breachdirectory_user: "BreachDirectory (usuario)",
    breachdirectory_pass: "BreachDirectory (contraseña)", weleakinfo_pub: "WeLeakInfo (pública)", weleakinfo_priv: "WeLeakInfo (privada)",
  };

  async function loadSecrets() { secrets = await request<Secrets>("/api/credentials"); }
  async function saveKeys(event: SubmitEvent) {
    event.preventDefault(); busy = true; error = "";
    try {
      const values = Object.fromEntries(Object.entries(keyValues).filter(([, v]) => v.trim()));
      secrets = await request<Secrets>("/api/credentials/h8mail", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ values }) });
      keyValues = {}; message = "Claves de h8mail guardadas.";
    } catch (e) { error = (e as Error).message; } finally { busy = false; }
  }
  async function removeKey(key: string) {
    busy = true;
    try { secrets = await request<Secrets>("/api/credentials/h8mail", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ values: { [key]: null } }) }); }
    catch (e) { error = (e as Error).message; } finally { busy = false; }
  }
  async function ghuntLogin(event: SubmitEvent) {
    event.preventDefault(); busy = true; error = "";
    try {
      secrets = await request<Secrets>("/api/credentials/ghunt", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ method: ghuntMethod, secret: ghuntSecret }) });
      ghuntSecret = ""; message = "Credenciales de GHunt configuradas.";
    } catch (e) { error = (e as Error).message; } finally { busy = false; }
  }
  async function ghuntRemove() {
    busy = true;
    try { await request("/api/credentials/ghunt", { method: "DELETE" }); await loadSecrets(); message = "Credenciales de GHunt eliminadas."; }
    catch (e) { error = (e as Error).message; } finally { busy = false; }
  }

  async function load() {
    try {
      const info = await request<{ engines: Engine[]; isolation_error: string | null }>("/api/engines");
      engines = info.engines; isolation = info.isolation_error;
      health = await request<Health>("/api/health");
    } catch (e) { error = (e as Error).message; }
  }
  onMount(() => { void load(); void loadSecrets(); });

  async function recheck() {
    busy = true;
    try { await request("/api/engines/recheck", { method: "POST" }); await load(); message = "Diagnóstico de motores actualizado."; }
    catch (e) { error = (e as Error).message; } finally { busy = false; }
  }

  async function download(path: string, name: string) {
    error = ""; message = ""; busy = true;
    try {
      const blob = await (await fetchLocal(path)).blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob); link.download = name; link.click();
      URL.revokeObjectURL(link.href);
      message = "Archivo generado. Guárdalo fuera del repositorio.";
    } catch (e) { error = (e as Error).message; } finally { busy = false; }
  }

  async function review(kind: "case" | "restore", event: Event) {
    const file = (event.currentTarget as HTMLInputElement).files?.[0];
    if (!file) return;
    error = ""; message = ""; busy = true;
    try {
      const path = kind === "case" ? "/api/portability/case/preview" : "/api/portability/restore/preview";
      const result = await request<Record<string, any> & { token: string; collision?: boolean }>(path, { method: "POST", body: file, headers: { "Content-Type": "application/zip" } });
      pending = { kind, file, review: result };
      strategy = "reject";
    } catch (e) { error = (e as Error).message; } finally { busy = false; }
  }

  async function apply() {
    if (!pending) return;
    confirming = false;
    busy = true; error = "";
    try {
      const query = new URLSearchParams({ token: pending.review.token, confirm: "true" });
      if (pending.kind === "case") query.set("strategy", strategy);
      const path = pending.kind === "case" ? "/api/portability/case/apply" : "/api/portability/restore/apply";
      await request(`${path}?${query}`, { method: "POST", body: pending.file, headers: { "Content-Type": "application/zip" } });
      message = pending.kind === "case" ? "Expediente importado." : "Copia restaurada.";
      pending = undefined;
      await onrestore();
      await load();
    } catch (e) { error = (e as Error).message; } finally { busy = false; }
  }
</script>

<div class="title"><div><div class="eyebrow">Sistema</div><h1>Configuración</h1><p>Diagnóstico local, catálogo y datos privados.</p></div></div>
{#if error}<p role="alert" class="notice error">{error}</p>{/if}
{#if message}<p role="status" class="notice">{message}</p>{/if}

<section class="box" aria-labelledby="tools-local">
  <div class="sectionhead"><h2 id="tools-local">Herramientas locales</h2>
    <button type="button" onclick={recheck} disabled={busy}>Comprobar de nuevo</button></div>
  {#if isolation}<p class="hint">{isolation}</p>{/if}
  <table>
    <thead><tr><th>Motor</th><th>Versión fijada</th><th>Detectada</th><th>Estado</th></tr></thead>
    <tbody>
      {#each engines as engine (engine.id)}
        <tr><td>{engine.name}</td><td>{engine.pin}</td><td>{engine.version ?? "-"}</td>
          <td>{engine.available ? "Disponible" : `No disponible: ${engine.reason ?? "-"}`}</td></tr>
      {/each}
    </tbody>
  </table>
  <p class="small">Reparación: ejecuta <code>./inspector-g repair</code> en Linux o reconstruye la imagen con Docker Compose desde el anfitrión. Las credenciales se guardan sin cifrar, con permisos 0600, fuera del repositorio, y nunca se muestran.</p>
  {#if secrets}
  <div class="credentials">
    <form class="cred" onsubmit={saveKeys}>
      <h3>h8mail · claves de API (opcionales) <span class="badge">{Object.values(secrets.h8mail).filter(Boolean).length} configuradas</span></h3>
      <p class="small">De los resultados solo se guardan los nombres de las fuentes de filtración; nunca contraseñas ni hashes.</p>
      <details><summary>Configurar claves</summary><div class="keys">
      {#each Object.entries(KEY_LABELS) as [key, label] (key)}
        <label class="field">{label} {#if secrets.h8mail[key]}<span class="badge ok">Configurada</span>{/if}
          <span class="row inline"><input type="password" autocomplete="off" bind:value={keyValues[key]} placeholder={secrets.h8mail[key] ? "Sustituir valor" : "Sin configurar"} />
          {#if secrets.h8mail[key]}<button type="button" class="ghost danger" onclick={() => removeKey(key)}>Eliminar</button>{/if}</span></label>
      {/each}
      </div>
      <button class="primary" disabled={busy}>Guardar claves</button></details>
    </form>
    <form class="cred" onsubmit={ghuntLogin}>
      <h3>GHunt · sesión de Google {#if secrets.ghunt.configured}<span class="badge ok">Configurada</span>{:else}<span class="badge warn">Sin configurar</span>{/if}</h3>
      <p class="small">Usa la extensión GHunt Companion o un token propio. El valor se guarda solo en la carpeta privada de datos.</p>
      <label class="field">Método
        <select bind:value={ghuntMethod}><option value="companion">Texto codificado de GHunt Companion</option><option value="oauth">Token OAuth</option><option value="master">Master token</option></select></label>
      <label class="field">Credencial<textarea bind:value={ghuntSecret} required minlength="8" autocomplete="off"></textarea></label>
      <div class="row"><button class="primary" disabled={busy}>Configurar GHunt</button>
        {#if secrets.ghunt.configured}<button type="button" class="danger" disabled={busy} onclick={ghuntRemove}>Eliminar credenciales</button>{/if}</div>
    </form>
  </div>
  {/if}
</section>

<section class="box" aria-label="Catálogo"><KnowledgeCatalogControls /></section>

<section class="box" aria-labelledby="data-local">
  <div class="sectionhead"><h2 id="data-local">Datos y copias</h2></div>
  {#if health}
    <dl class="kv">
      <dt>Carpeta de datos</dt><dd>{health.data_dir}</dd>
      <dt>SQLite</dt><dd>{health.sqlite === "ok" ? "Íntegra" : health.sqlite}</dd>
      <dt>Almacenamiento</dt><dd>{health.storage_writable ? "Escritura permitida" : "Sin permiso de escritura"} · {(health.free_bytes / 1e9).toFixed(1)} GB libres</dd>
      <dt>Catálogo</dt><dd>{health.catalog_error ?? "Válido"}</dd>
      <dt>Plataforma</dt><dd>{health.platform}</dd>
    </dl>
  {/if}
  <div class="row">
    <button type="button" disabled={busy} onclick={() => download("/api/portability/backup", "inspector-g-copia.zip")}>Crear copia de seguridad</button>
    <button type="button" disabled={busy || !caseId} onclick={() => download(`/api/cases/${caseId}/export`, "expediente.zip")}>Exportar expediente activo</button>
  </div>
  <div class="row files">
    <label class="file-button">Importar expediente (ZIP)…<input type="file" accept=".zip" onchange={(e) => review("case", e)} disabled={busy} /></label>
    <label class="file-button">Restaurar copia de seguridad (ZIP)…<input type="file" accept=".zip" onchange={(e) => review("restore", e)} disabled={busy} /></label>
  </div>
  {#if pending}
    <div class="hint" role="region" aria-label="Vista previa de importación">
      <p>Validado: {pending.file.name}. {pending.kind === "restore" ? "Sustituirá los datos actuales tras confirmar." : pending.review.collision ? "Ya existe un expediente con el mismo identificador." : "No hay conflicto."}</p>
      {#if pending.kind === "restore"}
        <p>Copia: {pending.review.cases} expedientes y {pending.review.files} archivos. Actual: {pending.review.current_cases} expedientes y {pending.review.current_files} archivos.</p>
      {:else}
        <p>Contenido: {pending.review.evidence} evidencias, {pending.review.files} archivos, {pending.review.reports} informes y {pending.review.progress} pasos completados.</p>
        {#if pending.review.replace_blocked}<p>Hay ejecuciones activas en el expediente existente: cancélalas antes de sustituirlo.</p>{/if}
      {/if}
      {#if pending.kind === "case"}
        <label class="field">Resolución
          <select bind:value={strategy}>
            {#if !pending.review.collision}<option value="reject">Importar</option>{:else}<option value="reject">Rechazar</option><option value="replace" disabled={pending.review.replace_blocked}>Sustituir el existente</option>{/if}
            <option value="copy">Importar como copia con nuevos IDs</option>
          </select></label>
      {/if}
      <div class="row"><button type="button" onclick={() => (pending = undefined)}>Cancelar</button>
        <button class="primary" type="button" disabled={busy} onclick={() => (pending?.kind === "restore" ? (confirming = true) : apply())}>Confirmar</button></div>
    </div>
  {/if}
</section>

<Modal bind:open={confirming} title="Restaurar copia de seguridad" eyebrow="Confirmación">
  <p>La restauración sustituye todos los expedientes actuales. La copia anterior se conserva hasta validar el reemplazo.</p>
  <div class="row"><button type="button" onclick={() => (confirming = false)}>Cancelar</button>
    <button class="danger" type="button" disabled={busy} onclick={apply}>Restaurar</button></div>
</Modal>

<style>
  .credentials { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 28px; margin-top: 18px; align-items: start; }
  .keys { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 14px; margin: 14px 0; }
  .files { margin-top: 14px; }
  .file-button { position: relative; display: inline-flex; align-items: center; min-height: var(--control-h); padding: 10px 16px; border: 1px solid var(--edge); background: var(--soft); color: var(--b); font: 650 13px/1.25 var(--sans); cursor: pointer; border-radius: var(--radius); }
  .file-button:hover, .file-button:focus-within { border-color: var(--b); }
  .file-button input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
  dl.kv { display: grid; grid-template-columns: 145px minmax(0, 1fr); gap: 8px 14px; margin: 0 0 16px; }
  dl.kv dt { color: #9aaac0; } dl.kv dd { margin: 0; overflow-wrap: anywhere; }
  .cred { border-top: 1px solid var(--line); padding-top: 14px; }
  .inline { display: flex; gap: 10px; align-items: center; }
  .inline input { flex: 1; }
  table { width: 100%; border-collapse: collapse; }
  th, td { text-align: left; padding: 8px; border-bottom: 1px solid var(--line); }
  .sectionhead { display: flex; justify-content: space-between; align-items: center; }
</style>
