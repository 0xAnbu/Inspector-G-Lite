<script lang="ts">
  import { onMount } from "svelte";
  import { fetchLocal, json, request } from "./api";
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
  type Secrets = { h8mail: Record<string, boolean>; h8mail_default: string[]; ghunt: { configured: boolean } };
  let secrets = $state<Secrets>();
  let keyValues = $state<Record<string, string>>({});
  let ghuntMethod = $state("companion");
  let ghuntSecret = $state("");
  // How to obtain each h8mail key. Every key is optional; without them only the public Leak-Lookup key is used.
  type KeyInfo = { label: string; cost: "Gratis" | "De pago"; steps: string[]; link: string };
  const KEYS: Record<string, KeyInfo> = {
    "leak-lookup_pub": { label: "Leak-Lookup · clave pública", cost: "Gratis", link: "https://leak-lookup.com",
      steps: ["Viene incluida: es la clave pública de ejemplo que trae h8mail y se usa si no pones otra.",
        "Solo devuelve el nombre de las filtraciones donde aparece el correo, no su contenido."] },
    "leak-lookup_priv": { label: "Leak-Lookup · clave de tu cuenta", cost: "Gratis", link: "https://leak-lookup.com/account/register",
      steps: ["Regístrate gratis en leak-lookup.com y confirma el correo.", "En tu cuenta (Account → API) copia la clave de API.",
        "Pégala aquí. Con cuenta gratuita sigue mostrando solo nombres de filtraciones."] },
    hunterio: { label: "Hunter.io", cost: "Gratis", link: "https://hunter.io/api-keys",
      steps: ["Crea una cuenta gratuita en hunter.io.", "Abre «API» en tu cuenta (hunter.io/api-keys).",
        "Copia la «API key» y pégala aquí. Encuentra otros correos del mismo dominio."] },
    emailrep: { label: "EmailRep", cost: "Gratis", link: "https://emailrep.io/key",
      steps: ["Pide una clave gratuita con el formulario de emailrep.io/key.", "Llega por correo (puede tardar).",
        "Pégala aquí. Da la reputación del correo: antigüedad, filtraciones, perfiles."] },
    intelx_key: { label: "Intelligence X", cost: "Gratis", link: "https://intelx.io/account?tab=developer",
      steps: ["Regístrate gratis en intelx.io.", "Con la sesión iniciada abre intelx.io/account?tab=developer.",
        "Copia tu «API Key» y pégala aquí. Las cuentas gratuitas devuelven pocos resultados."] },
    hibp: { label: "Have I Been Pwned", cost: "De pago", link: "https://haveibeenpwned.com/API/Key",
      steps: ["Requiere suscripción mensual.", "Cómprala en haveibeenpwned.com/API/Key y pega la clave aquí."] },
    snusbase_token: { label: "Snusbase · token", cost: "De pago", link: "https://snusbase.com",
      steps: ["Con una suscripción, copia tu token de API desde tu cuenta de snusbase.com."] },
    snusbase_url: { label: "Snusbase · URL de la API", cost: "De pago", link: "https://snusbase.com",
      steps: ["Solo si Snusbase te indica una URL de API distinta de la habitual; si no, déjalo vacío."] },
    dehashed_email: { label: "DeHashed · correo de la cuenta", cost: "De pago", link: "https://dehashed.com",
      steps: ["Escribe el correo con el que te registraste en DeHashed (requiere suscripción con API)."] },
    dehashed_key: { label: "DeHashed · clave de API", cost: "De pago", link: "https://dehashed.com",
      steps: ["En tu cuenta de DeHashed, sección API, copia la clave y pégala aquí."] },
    breachdirectory_user: { label: "BreachDirectory · usuario", cost: "De pago", link: "https://breachdirectory.org",
      steps: ["Usuario de tu cuenta de breachdirectory.org con acceso a la API."] },
    breachdirectory_pass: { label: "BreachDirectory · contraseña", cost: "De pago", link: "https://breachdirectory.org",
      steps: ["Contraseña de esa misma cuenta. Se guarda solo en la carpeta privada de datos."] },
  };

  type Preferences = { maigret_top_sites: number; wmn_nsfw: boolean; phone_region: string };
  let preferences = $state<Preferences>();
  async function loadSecrets() { secrets = await request<Secrets>("/api/credentials"); }
  async function loadPreferences() { preferences = await request<Preferences>("/api/preferences"); }
  async function savePreferences(event: SubmitEvent) {
    event.preventDefault();
    if (!preferences) return;
    busy = true; error = "";
    try {
      preferences = await request<Preferences>("/api/preferences", json({ ...preferences, phone_region: preferences.phone_region.toUpperCase() }, "PUT"));
      message = "Preferencias de los motores guardadas.";
    } catch (e) { error = (e as Error).message; } finally { busy = false; }
  }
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
  onMount(() => { void load(); void loadSecrets(); void loadPreferences(); });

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
  {#if preferences}
    <form class="prefs" onsubmit={savePreferences}>
      <h3>Preferencias de los motores</h3>
      <p class="small">Sin lista de plataformas en el contexto, Sherlock revisa todos sus sitios y Maigret los N más populares.</p>
      <div class="prefs-grid">
        <label class="field">Sitios que revisa Maigret
          <input type="number" min="50" max="3000" step="50" required bind:value={preferences.maigret_top_sites} />
          <span class="small">Más sitios, más resultados y más lento (50–3000).</span></label>
        <label class="field">País por defecto de los teléfonos
          <input required pattern={"[A-Za-z]{2}"} maxlength="2" bind:value={preferences.phone_region} />
          <span class="small">Para números sin prefijo internacional (ES, MX, AR…).</span></label>
        <label class="choice nsfw"><input type="checkbox" bind:checked={preferences.wmn_nsfw} /> Incluir sitios para adultos en WhatsMyName</label>
      </div>
      <button class="primary" disabled={busy}>Guardar preferencias</button>
    </form>
  {/if}
  {#if secrets}
  <div class="credentials">
    <form class="cred" onsubmit={saveKeys}>
      <h3>h8mail · claves de API (opcionales) <span class="badge">{Object.values(secrets.h8mail).filter(Boolean).length} configuradas</span></h3>
      <p class="small">De los resultados solo se guardan los nombres de las fuentes de filtración; nunca contraseñas ni hashes.</p>
      <div class="keys">
      {#each Object.entries(KEYS) as [key, info] (key)}
        {@const builtIn = !secrets.h8mail[key] && secrets.h8mail_default.includes(key)}
        <details class="key">
          <summary>{info.label} <span class={`badge ${info.cost === "Gratis" ? "" : "warn"}`}>{info.cost}</span>
            {#if secrets.h8mail[key]}<span class="badge ok">Configurada</span>{:else if builtIn}<span class="badge ok">Incluida</span>{/if}</summary>
          <ol class="steps">{#each info.steps as step, index (index)}<li>{step}</li>{/each}</ol>
          <a class="small" href={info.link} target="_blank" rel="noopener noreferrer">{info.link.replace("https://", "")} ↗</a>
          <label class="field">Valor
            <span class="row inline"><input type="password" autocomplete="off" bind:value={keyValues[key]} placeholder={secrets.h8mail[key] ? "Sustituir valor" : builtIn ? "Usando la clave incluida" : "Sin configurar"} />
            {#if secrets.h8mail[key]}<button type="button" class="ghost danger" onclick={() => removeKey(key)}>Eliminar</button>{/if}</span></label>
        </details>
      {/each}
      </div>
      <button class="primary" disabled={busy}>Guardar claves</button>
    </form>
    <form class="cred" onsubmit={ghuntLogin}>
      <h3>GHunt · sesión de Google {#if secrets.ghunt.configured}<span class="badge ok">Configurada</span>{:else}<span class="badge warn">Sin configurar</span>{/if}</h3>
      <p class="small">Usa una cuenta de Google secundaria. El valor se guarda solo en la carpeta privada de datos.</p>
      <details class="key"><summary>Cómo obtener la credencial</summary>
        <ol class="steps">
          <li>En Chrome o Firefox instala la extensión «GHunt Companion».</li>
          <li>Inicia sesión en Google con la cuenta que vayas a usar (mejor una secundaria).</li>
          <li>Abre la extensión y elige el método 2 («base64»): copia el texto que genera.</li>
          <li>Aquí deja el método «Texto codificado de GHunt Companion», pega el texto y pulsa «Configurar GHunt».</li>
        </ol>
        <a class="small" href="https://github.com/mxrch/ghunt_companion" target="_blank" rel="noopener noreferrer">github.com/mxrch/ghunt_companion ↗</a>
      </details>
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
  .prefs { border-top: 1px solid var(--line); margin-top: 18px; padding-top: 14px; }
  .prefs-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: 12px 18px; align-items: start; margin: 12px 0; }
  .nsfw { align-self: center; }
  .keys { display: grid; gap: 6px; margin: 14px 0; }
  .key { border: 1px solid var(--line); padding: 8px 12px; }
  .key[open] { border-color: var(--edge); }
  .key > summary { cursor: pointer; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-weight: 650; font-size: 13px; }
  .steps { margin: 10px 0 6px; padding-left: 20px; color: var(--muted); font-size: 13px; line-height: 1.55; }
  .key .field { margin-top: 10px; }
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
