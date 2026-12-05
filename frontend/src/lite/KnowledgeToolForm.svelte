<script lang="ts">
  import { untrack } from "svelte";
  import { adapters, costs, geographies, integrations, statuses, types, type Category, type InputType, type ToolFields } from "./knowledge";

  let { initial, categories, busy, bulk = false, changesOnly = false, onsave }: {
    initial: ToolFields; categories: Category[]; busy: boolean; bulk?: boolean; changesOnly?: boolean;
    onsave: (changes: Partial<ToolFields>) => Promise<void>;
  } = $props();
  const seed = untrack(() => JSON.parse(JSON.stringify(initial)) as ToolFields);
  let draft = $state<ToolFields>(structuredClone(seed));
  let aliasText = $state(untrack(() => initial.aliases.join("\n")));
  let templateUrl = $state(untrack(() => initial.template?.url ?? ""));
  let templateType = $state<InputType>(untrack(() => initial.template?.input_type ?? "domain"));
  let selected = $state<(keyof ToolFields)[]>([]);
  const triFields = [
    ["spain_available", "Disponible desde España"], ["account_required", "Requiere cuenta"],
    ["api_key_required", "Requiere clave API"], ["subscription_required", "Requiere suscripción"],
  ] as const;
  const textFields = [
    ["description", "Descripción"], ["url_note", "Motivo de ausencia de enlace"], ["instructions", "Instrucciones"],
    ["verification_note", "Fuente o nota de verificación"], ["notes", "Notas"],
  ] as const;

  async function submit(event: SubmitEvent) {
    event.preventDefault();
    const next = $state.snapshot(draft);
    next.aliases = [...new Set(aliasText.split("\n").map(item => item.trim()).filter(Boolean))];
    next.url = next.url?.trim() || null;
    next.verified_on = next.verified_on || null;
    next.template = templateUrl.trim() ? { input_type: templateType, url: templateUrl.trim() } : null;
    if (!bulk) {
      await onsave(changesOnly ? Object.fromEntries((Object.keys(next) as (keyof ToolFields)[])
        .filter(key => JSON.stringify(next[key]) !== JSON.stringify(seed[key])).map(key => [key, next[key]])) : next);
      return;
    }
    await onsave(Object.fromEntries(selected.map(key => [key, next[key]])));
  }
</script>

{#snippet field(key: keyof ToolFields, label: string, input: import("svelte").Snippet)}
  <div class="editor-field">
    {#if bulk}<label class="inline"><input type="checkbox" value={key} bind:group={selected} /> Cambiar {label.toLocaleLowerCase("es")}</label>{/if}
    <fieldset disabled={busy || (bulk && !selected.includes(key))}>
      <label class="field"><span>{label}</span>{@render input()}</label>
    </fieldset>
  </div>
{/snippet}

<form onsubmit={submit}>
  {#if bulk}<p>Marca únicamente los campos que quieres cambiar en todas las fichas seleccionadas. Los demás se conservan.</p>{/if}
  <div class="editor-grid">
    {#if !bulk}<label class="field"><span>Nombre</span><input bind:value={draft.name} required maxlength="250" /></label>{/if}
    {#snippet categoryInput()}<select bind:value={draft.category_id} required>
      <option value="" disabled>Selecciona una categoría</option>
      {#each categories as category (category.id)}<option value={category.id}>{category.name}</option>{/each}
    </select>{/snippet}
    {@render field("category_id", "Categoría", categoryInput)}
    {#snippet costInput()}<select bind:value={draft.cost}>
      <option value={null}>-</option>{#each Object.entries(costs) as [id, label] (id)}<option value={id}>{label}</option>{/each}
    </select>{/snippet}
    {@render field("cost", "Coste", costInput)}
    {#snippet stateInput()}<select bind:value={draft.status}>
      <option value={null}>-</option>{#each Object.entries(statuses) as [id, label] (id)}<option value={id}>{label}</option>{/each}
    </select>{/snippet}
    {@render field("status", "Estado", stateInput)}
    {#snippet urlInput()}<input type="url" bind:value={draft.url} maxlength="4096" />{/snippet}
    {@render field("url", "URL oficial", urlInput)}
    {#snippet aliasesInput()}<textarea bind:value={aliasText} placeholder="Un alias por línea" rows="2"></textarea>{/snippet}
    {@render field("aliases", "Alias", aliasesInput)}
    {#snippet favoriteInput()}<input type="checkbox" bind:checked={draft.favorite} />{/snippet}
    {@render field("favorite", "Favorita", favoriteInput)}
    {#snippet hiddenInput()}<input type="checkbox" bind:checked={draft.hidden} />{/snippet}
    {@render field("hidden", "Oculta", hiddenInput)}
  </div>
  <details>
    <summary>Atributos y procedencia</summary>
    <div class="editor-grid">
      {#snippet integrationInput()}<select bind:value={draft.integration}>
        {#each Object.entries(integrations) as [id, label] (id)}<option value={id}>{label}</option>{/each}
      </select>{/snippet}
      {@render field("integration", "Integración", integrationInput)}
      {#snippet adapterInput()}<select bind:value={draft.adapter_id}>
        <option value={null}>-</option>{#each adapters as adapter (adapter)}<option value={adapter}>{adapter}</option>{/each}
      </select>{/snippet}
      {@render field("adapter_id", "Adaptador registrado", adapterInput)}
      {#snippet geographyInput()}<select bind:value={draft.geography}>
        <option value={null}>-</option>{#each Object.entries(geographies) as [id, label] (id)}<option value={id}>{label}</option>{/each}
      </select>{/snippet}
      {@render field("geography", "Acceso geográfico", geographyInput)}
      {#each triFields as [key, label] (key)}
        {#snippet triInput()}<select bind:value={draft[key]}>
          <option value={null}>-</option><option value={true}>Sí</option><option value={false}>No</option>
        </select>{/snippet}
        {@render field(key, label, triInput)}
      {/each}
      {#snippet dateInput()}<input type="date" bind:value={draft.verified_on} />{/snippet}
      {@render field("verified_on", "Última verificación", dateInput)}
      {#snippet verificationInput()}<select bind:value={draft.verification_kind}>
        <option value={null}>-</option><option value="own">Propia</option><option value="documented">Documental</option>
      </select>{/snippet}
      {@render field("verification_kind", "Tipo de verificación", verificationInput)}
      {#each textFields as [key, label] (key)}
        {#snippet textInput()}<textarea bind:value={draft[key]} rows="2" maxlength="60000" required={key === "url_note" && !bulk && !draft.url?.trim()}></textarea>{/snippet}
        {@render field(key, label, textInput)}
      {/each}
    </div>
    <fieldset>
      <legend>Tipos de datos compatibles</legend>
      {#if bulk}<label class="inline"><input type="checkbox" value="input_types" bind:group={selected} /> Cambiar tipos compatibles</label>{/if}
      <div class="choices">
        {#each Object.entries(types) as [id, label] (id)}
          <label class="inline"><input type="checkbox" value={id} bind:group={draft.input_types} disabled={busy || (bulk && !selected.includes("input_types"))} /> {label}</label>
        {/each}
      </div>
    </fieldset>
    <fieldset>
      <legend>Plantilla de consulta externa</legend>
      {#if bulk}<label class="inline"><input type="checkbox" value="template" bind:group={selected} /> Cambiar plantilla</label>{/if}
      <fieldset disabled={busy || (bulk && !selected.includes("template"))}>
        <label class="field"><span>Tipo de dato de la plantilla</span><select bind:value={templateType}>
          {#each Object.entries(types).filter(([id]) => id !== "file" && id !== "image") as [id, label] (id)}
            <option value={id}>{label}</option>
          {/each}
        </select></label>
        <label class="field"><span>URL de plantilla</span><input bind:value={templateUrl} maxlength="4096" /></label>
        <p class="hint">Incluye una vez el marcador <code>{`{${templateType}}`}</code> en ruta o consulta, nunca en el dominio. No escribas datos de expediente en la plantilla.</p>
      </fieldset>
    </fieldset>
  </details>
  <div class="actions"><button class="primary" disabled={busy || (bulk && !selected.length)}>{bulk ? "Aplicar a la selección" : "Guardar ficha"}</button></div>
</form>

<style>
  .editor-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr)); gap: var(--space-3); }
  .editor-field > fieldset, fieldset > fieldset { border: 0; padding: 0; margin: 0; min-width: 0; }
  .choices { display: flex; flex-wrap: wrap; gap: var(--space-3); }
  details > .editor-grid, .actions { margin-top: var(--space-4); }
</style>
