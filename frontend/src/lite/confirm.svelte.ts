// One confirmation dialog for the whole application (rendered by ConfirmHost in Workspace).
export type ConfirmRequest = { title: string; message: string; confirm: string; danger: boolean; resolve: (ok: boolean) => void };

export const confirmation = $state<{ current: ConfirmRequest | null }>({ current: null });

export function confirmAction(message: string, options: { title?: string; confirm?: string; danger?: boolean } = {}): Promise<boolean> {
  confirmation.current?.resolve(false);
  return new Promise((resolve) => {
    confirmation.current = {
      title: options.title ?? "Confirmar",
      message,
      confirm: options.confirm ?? "Confirmar",
      danger: options.danger ?? true,
      resolve,
    };
  });
}
