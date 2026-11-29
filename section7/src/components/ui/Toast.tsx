// ui/Toast — E1. ONE polite live region for the whole app (mounted by AppShell).
// toast("Key revoked.") from anywhere adds a message; the region is always in
// the DOM so screen readers hear additions. Info and success leave after 6 s;
// a danger toast stays until dismissed, because an error you missed is lost
// work (rule 4). Every toast has a Dismiss button. No sound, no stacking spam:
// at most 3 are kept, oldest dropped first.

import * as React from "react";
import { cx } from "./lib";

export type ToastTone = "info" | "success" | "danger";

export interface ToastItem {
  id: number;
  message: string;
  tone: ToastTone;
}

export const TOAST_LIMIT = 3;
export const TOAST_MS = 6000;

export function createToastStore() {
  let items: ToastItem[] = [];
  let seq = 0;
  const listeners = new Set<() => void>();
  const emit = () => listeners.forEach((l) => l());
  return {
    add(message: string, tone: ToastTone = "info"): number {
      seq += 1;
      items = [...items, { id: seq, message, tone }].slice(-TOAST_LIMIT);
      emit();
      return seq;
    },
    dismiss(id: number): void {
      const next = items.filter((t) => t.id !== id);
      if (next.length !== items.length) {
        items = next;
        emit();
      }
    },
    subscribe(listener: () => void): () => void {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    get(): ToastItem[] {
      return items;
    },
  };
}

/** Whether a toast leaves on its own (errors stay until dismissed). */
export function autoDismisses(tone: ToastTone): boolean {
  return tone !== "danger";
}

export const toasts = createToastStore();

/** Show a short confirmation. Use for results of an action, never for errors
 *  that block the page (those stay inline with ErrorState). */
export function toast(message: string, tone: ToastTone = "info"): number {
  return toasts.add(message, tone);
}

const EMPTY: ToastItem[] = [];
const TONE: Record<ToastTone, string> = {
  info: "border-border",
  success: "border-success-border",
  danger: "border-danger-border",
};

export function Toaster({ store = toasts }: { store?: ReturnType<typeof createToastStore> }) {
  const items = React.useSyncExternalStore(store.subscribe, store.get, () => EMPTY);
  React.useEffect(() => {
    const timers = items
      .filter((t) => autoDismisses(t.tone))
      .map((t) => setTimeout(() => store.dismiss(t.id), TOAST_MS));
    return () => timers.forEach(clearTimeout);
  }, [items, store]);
  return (
    <div
      role="status"
      aria-live="polite"
      aria-label="Notifications"
      data-testid="toaster"
      className="pointer-events-none fixed right-4 bottom-4 z-[var(--z-toast)] grid w-[min(360px,calc(100vw-32px))] gap-2"
    >
      {items.map((t) => (
        <div
          key={t.id}
          className={cx(
            "pointer-events-auto flex items-start justify-between gap-3 rounded-sm border bg-panel p-3 text-sm text-text shadow-popover",
            "transition-[opacity,transform] duration-240 ease-enter starting:translate-y-2 starting:opacity-0",
            TONE[t.tone],
          )}
        >
          <span>
            {t.tone === "danger" ? <span className="text-danger">Error: </span> : null}
            {t.message}
          </span>
          <button type="button" className="btn" onClick={() => store.dismiss(t.id)}>
            Dismiss
          </button>
        </div>
      ))}
    </div>
  );
}
