<script lang="ts">
  import type { Snippet } from "svelte";

  // Native <dialog>: Escape closes it, focus moves inside on open and returns to the opener on close.
  let {
    open = $bindable(false),
    title,
    eyebrow,
    wide = false,
    mayClose,
    onclose,
    children,
  }: {
    open?: boolean;
    title: string;
    eyebrow?: string;
    wide?: boolean;
    mayClose?: () => boolean | Promise<boolean>;
    onclose?: () => void;
    children: Snippet;
  } = $props();

  let dialog = $state<HTMLDialogElement>();
  let opener: Element | null = null;
  // A `close` event is only reported when this modal had really been shown: a spurious one (the platform
  // closing a dialog that was never opened) must not tell the parent that the investigator dismissed it.
  let shown = false;
  const id = $props.id();

  $effect(() => {
    if (!dialog) return;
    if (open && !dialog.open) {
      opener = document.activeElement;
      shown = true;
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  });

  async function requestClose() {
    if (!mayClose || await mayClose()) open = false;
  }

  function closed() {
    const wasShown = shown;
    shown = false;
    open = false;
    if (!wasShown) return;
    onclose?.();
    if (opener instanceof HTMLElement && opener.isConnected) opener.focus();
  }
</script>

<dialog bind:this={dialog} class:wide aria-labelledby="{id}-title" onclose={closed}
  oncancel={(event) => { if (mayClose) { event.preventDefault(); void requestClose(); } }}>
  <div class="modalhead">
    <div>
      {#if eyebrow}<div class="eyebrow">{eyebrow}</div>{/if}
      <h2 id="{id}-title">{title}</h2>
    </div>
    <button type="button" class="close" aria-label="Cerrar" onclick={requestClose}>✕</button>
  </div>
  <div class="modalbody">{@render children()}</div>
</dialog>

<style>
  dialog {
    padding: 0;
    width: min(40rem, calc(100% - 1.5rem));
  }
  dialog.wide {
    max-width: min(64rem, calc(100% - 1.5rem));
    width: min(64rem, calc(100% - 1.5rem));
  }
  .modalhead {
    align-items: start;
    background: var(--modal-head);
    border-bottom: 1px solid var(--line);
    display: flex;
    gap: var(--space-3);
    justify-content: space-between;
    padding: 18px 22px 14px;
  }
  h2 {
    margin-top: 6px;
  }
  .close {
    flex: none;
    min-width: var(--control-h);
  }
  .modalbody {
    padding: 18px 22px 22px;
  }
</style>
