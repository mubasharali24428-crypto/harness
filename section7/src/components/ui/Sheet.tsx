// ui/Sheet — E1. A side or bottom panel on the native modal <dialog>: the rest
// of the page goes inert, Esc closes, focus moves in and returns to the opener
// on close (browser behaviour, no focus-trap code). Used for the phone right
// pane in E8; "bottom" is the phone shape, "right" the desktop drawer.
// Motion: slides in with @starting-style (Tailwind `starting:`); the global
// prefers-reduced-motion rule makes it instant.

import * as React from "react";
import { cx } from "./lib";

type DialogEl = HTMLDialogElement & { showModal?: () => void };

export interface SheetProps {
  open: boolean;
  /** Called with false on Esc, backdrop click or the close button. */
  onOpenChange: (open: boolean) => void;
  title: string;
  /** One line under the title. */
  description?: string;
  side?: "right" | "bottom";
  children: React.ReactNode;
  testId?: string;
}

const SIDE: Record<NonNullable<SheetProps["side"]>, string> = {
  right:
    "ml-auto mr-0 h-dvh max-h-dvh w-[min(420px,100vw)] border-0 border-l starting:translate-x-full",
  bottom:
    "mt-auto mb-0 max-h-[85dvh] w-full max-w-none rounded-t-md border-0 border-t starting:translate-y-full",
};

export function Sheet({ open, onOpenChange, title, description, side = "right", children, testId }: SheetProps) {
  const ref = React.useRef<DialogEl | null>(null);
  const base = React.useId().replace(/[^a-zA-Z0-9_-]/g, "");
  React.useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open && typeof d.showModal === "function") d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-labelledby={`${base}-title`}
      aria-describedby={description ? `${base}-desc` : undefined}
      onClose={() => onOpenChange(false)}
      onClick={(e) => {
        // A click on the dialog box itself (not its content) is the backdrop.
        if (e.target === e.currentTarget) onOpenChange(false);
      }}
      data-testid={testId}
      className={cx(
        "fixed max-w-none border-border bg-panel p-0 text-text shadow-modal",
        "transition-transform duration-240 ease-enter backdrop:bg-scrim",
        SIDE[side],
      )}
    >
      <div className="grid gap-3 p-4">
        <div className="flex items-start justify-between gap-3">
          <div className="grid gap-1">
            <h2 id={`${base}-title`} className="m-0 text-md">
              {title}
            </h2>
            {description ? (
              <p id={`${base}-desc`} className="m-0 text-sm text-muted">
                {description}
              </p>
            ) : null}
          </div>
          <button type="button" className="btn" onClick={() => onOpenChange(false)}>
            Close
          </button>
        </div>
        <div>{children}</div>
      </div>
    </dialog>
  );
}
