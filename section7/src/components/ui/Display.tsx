// ui/Display — E1. Small presentational primitives: Badge, Kbd, Skeleton and
// IconButton. Status is never colour alone: a Badge always carries its text.

import * as React from "react";
import { Button, type ButtonProps } from "./Button";
import { Tooltip } from "./Floating";
import { cx } from "./lib";

export type BadgeTone = "neutral" | "accent" | "success" | "warning" | "danger" | "info";

const BADGE: Record<BadgeTone, string> = {
  neutral: "border-border bg-panel-2 text-text-2",
  accent: "border-[rgba(var(--accent-rgb),0.3)] bg-accent-soft text-accent",
  success: "border-success-border bg-success-bg text-success",
  warning: "border-warning-border bg-warning-bg text-warning",
  danger: "border-danger-border bg-danger-bg text-danger",
  info: "border-info-border bg-info-bg text-info",
};

export function Badge({
  tone = "neutral",
  children,
  className,
  testId,
}: {
  tone?: BadgeTone;
  children: React.ReactNode;
  className?: string;
  testId?: string;
}) {
  return (
    <span
      data-testid={testId}
      className={cx(
        "inline-flex items-center rounded-pill border px-2.5 py-0.5 text-xs font-strong whitespace-nowrap",
        BADGE[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

/** A key or chord, e.g. <Kbd>⌘K</Kbd>. Pass `label` when the glyph is not
 *  self-explanatory to a screen reader ("Command K"). */
export function Kbd({ children, label }: { children: React.ReactNode; label?: string }) {
  return (
    <kbd
      aria-label={label}
      className="inline-flex min-w-5 items-center justify-center rounded-sm border border-border bg-panel-2 px-1 text-xs text-text-2"
    >
      {children}
    </kbd>
  );
}

/** A grey placeholder bar. Decorative: the surrounding region carries the
 *  "Loading…" text and aria-busy (see LoadingState). */
export function Skeleton({ width = "100%", height = 10, className }: { width?: number | string; height?: number; className?: string }) {
  return <div aria-hidden="true" className={cx("skel rounded-sm", className)} style={{ width, height }} />;
}

export type IconButtonProps = Omit<ButtonProps, "children"> & {
  /** Accessible name and tooltip text (required: an icon is not a label). */
  label: string;
  /** The 16-px glyph or svg; hidden from assistive tech. */
  icon: React.ReactNode;
};

/** Square button with a required name, shown as a tooltip for sighted users. */
export function IconButton({ label, icon, style, ...rest }: IconButtonProps) {
  return (
    <Tooltip content={label} describe={false}>
      <Button
        {...rest}
        aria-label={label}
        style={{ padding: "4px 6px", minWidth: 28, minHeight: 28, lineHeight: 1, ...style }}
      >
        <span aria-hidden="true" className="inline-flex size-4 items-center justify-center">
          {icon}
        </span>
      </Button>
    </Tooltip>
  );
}
