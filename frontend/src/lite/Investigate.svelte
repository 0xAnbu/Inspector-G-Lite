<script lang="ts">
  import type { Scope } from "./api";
  import InvestigationPanel from "./InvestigationPanel.svelte";

  let { caseId, scope, name }: { caseId?: string; scope: Scope; name?: string } = $props();
</script>

<div class="title">
  <div>
    <div class="eyebrow">01 / Adquisición</div>
    <h1>Investigar</h1>
    {#if caseId}<p>{name} · Introduce un dato y elige las herramientas.</p>{/if}
  </div>
  {#if caseId}<a class="primary" href="#/evidencias?add=1">＋ Añadir evidencia manual</a>{/if}
</div>

{#if caseId}
  {#key `${caseId}/${scope}`}
    <InvestigationPanel {caseId} {scope} />
  {/key}
{:else}
  <p class="box">Crea un expediente para investigar y conservar evidencias.</p>
{/if}
