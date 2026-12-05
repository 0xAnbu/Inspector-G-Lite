<script lang="ts">
  import Modal from "../components/ui/Modal.svelte";
  import { confirmation } from "./confirm.svelte";

  let open = $state(false);
  $effect(() => { open = Boolean(confirmation.current); });

  function settle(ok: boolean) {
    const request = confirmation.current;
    confirmation.current = null;
    request?.resolve(ok);
  }
</script>

<Modal bind:open title={confirmation.current?.title ?? "Confirmar"} eyebrow="Confirmación" onclose={() => settle(false)}>
  {#if confirmation.current}
    <p>{confirmation.current.message}</p>
    <div class="actions confirm-actions">
      <button type="button" onclick={() => settle(false)}>Cancelar</button>
      <button type="button" class={confirmation.current.danger ? "danger" : "primary"} onclick={() => settle(true)}>{confirmation.current.confirm}</button>
    </div>
  {/if}
</Modal>

<style>
  .confirm-actions { justify-content: flex-end; border-top: 1px solid var(--line); padding-top: 14px; margin-bottom: 0; }
</style>
