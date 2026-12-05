<script lang="ts">
  import { tick } from "svelte";
  import Modal from "../components/ui/Modal.svelte";
  import { request, json, type Scope } from "./api";
  import { evidencePath, describe, kinds, type EvidenceDetail } from "./evidence";

  let { caseId, scope, open = $bindable(false), onsaved, onclose }: {
    caseId: string;
    scope: Scope;
    open?: boolean;
    onsaved?: (id: string) => void;
    onclose?: () => void;
  } = $props();
  let urlInput: HTMLInputElement;
  let url = $state("");
  let description = $state("");
  let title = $state("");
  let source = $state("");
  let kind = $state("note");
  let toolName = $state("");
  let toolId = $state("");
  let toolVersion = $state("");
  let confidence = $state<number | undefined>();
  let files = $state<File[]>([]);
  let drag = $state(false);
  let advanced = $state(false);
  let saving = $state(false);
  let error = $state("");
  let notice = $state("");
  let eventId = crypto.randomUUID();

  async function focusUrl() {
    await tick();
    urlInput?.focus();
  }
  $effect(() => { if (open) void focusUrl(); });

  function reset() {
    url = description = source = title = toolId = toolName = toolVersion = "";
    kind = "note";
    confidence = undefined;
    files = [];
    advanced = false;
    eventId = crypto.randomUUID();
  }

  function append(incoming: FileList | File[]) {
    files = [...files, ...Array.from(incoming).filter(file => !files.some(saved => saved.name === file.name && saved.size === file.size && saved.lastModified === file.lastModified))];
  }

  async function save(event: SubmitEvent) {
    event.preventDefault();
    if (saving) return;
    error = notice = "";
    if (!url.trim() && !source.trim()) {
      error = "Indica una procedencia si no hay URL.";
      advanced = true;
      return;
    }
    const repeat = (event.submitter as HTMLButtonElement | null)?.value === "again";
    const payload = {url: url.trim() || null, description, title: title.trim() || null, kind,
                     source: source.trim() || null, tool_name: toolName.trim() || null,
                     tool_id: toolId.trim() || null, tool_version: toolVersion.trim() || null,
                     confidence: confidence ?? null, event_id: eventId};
    let init = json(payload);
    if (files.length) {
      const form = new FormData();
      form.set("payload", JSON.stringify(payload));
      for (const file of files) form.append("files", file);
      init = {method: "POST", body: form};
    }
    saving = true;
    try {
      const result = await request<EvidenceDetail>(evidencePath(caseId, scope), init);
      reset();
      if (repeat && open) {
        notice = "Evidencia guardada. Puedes añadir otra.";
        await focusUrl();
      } else {
        open = false;
      }
      onsaved?.(result.id);
    } catch (reason) {
      error = describe(reason);
    } finally {
      saving = false;
    }
  }
</script>

<Modal bind:open title="Añadir evidencia" eyebrow="Evidencia manual" onclose={() => { notice = ""; error = ""; onclose?.(); }}>
  <form class="capture" onsubmit={save}>
    <label>URL de la fuente
      <input bind:this={urlInput} type="url" bind:value={url} maxlength="4000" placeholder="https://example.org/referencia" />
    </label>
    <label>Descripción
      <textarea bind:value={description} rows="4" maxlength="16000" required placeholder="¿Qué observaste?"></textarea>
    </label>
    <details bind:open={advanced}>
      <summary>Opciones avanzadas y adjuntos</summary>
      <div class="capture fields">
        <label>Título <input bind:value={title} maxlength="300" /></label>
        <label>Procedencia <input bind:value={source} maxlength="4000" placeholder="Necesaria si no hay URL" /></label>
        <label>Tipo
          <select bind:value={kind}>
            {#each Object.entries(kinds).filter(([id]) => id !== "evidence") as [id, label] (id)}<option value={id}>{label}</option>{/each}
          </select>
        </label>
        <label>Confianza (0–100, opcional) <input type="number" min="0" max="100" bind:value={confidence} /></label>
        <label>Herramienta <input bind:value={toolName} maxlength="300" /></label>
        <label>Versión de la herramienta <input bind:value={toolVersion} maxlength="180" /></label>
        <label>ID de la herramienta (opcional) <input bind:value={toolId} maxlength="180" /></label>
      </div>
      <div class:drag class="drop" role="group" aria-label="Zona de adjuntos"
        ondragover={(event) => { event.preventDefault(); drag = true; }}
        ondragleave={() => (drag = false)}
        ondrop={(event) => { event.preventDefault(); drag = false; if (event.dataTransfer) append(event.dataTransfer.files); }}>
        <label>Archivos adjuntos
          <input type="file" multiple onchange={(event) => { if (event.currentTarget.files) append(event.currentTarget.files); event.currentTarget.value = ""; }} />
        </label>
        <p>Selecciona o arrastra imágenes, capturas, PDF o documentos. Hasta 16 MiB por archivo.</p>
        {#if files.length}
          <ul>{#each files as file, index (file)}
            <li>{file.name} <button type="button" aria-label={`Quitar ${file.name}`} onclick={() => (files = files.filter((_, n) => n !== index))}>Quitar</button></li>
          {/each}</ul>
        {/if}
      </div>
    </details>
    {#if error}<p role="alert" class="error">{error}</p>{/if}
    {#if notice}<p role="status">{notice}</p>{/if}
    <div class="actions">
      <button type="submit" class="primary" disabled={saving}>Guardar</button>
      <button type="submit" value="again" disabled={saving}>Guardar y añadir otra</button>
    </div>
  </form>
</Modal>

<style>
  .capture, .capture label { display: grid; gap: .55rem; }
  .capture { gap: .9rem; }
  .capture :is(input,textarea,select) { width: 100%; }
  .fields { grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); margin-block: 1rem; }
  summary { cursor: pointer; }
  .drop { border: 1px dashed var(--line); padding: 1rem; border-radius: 10px; }
  .drag { border-color: var(--a); }
  .actions { display: flex; flex-wrap: wrap; gap: .65rem; }
  .error { color: var(--bad); }
  li { margin-block: .4rem; overflow-wrap: anywhere; }
</style>
