// ui/Floating — E1. Tooltip, Popover and DropdownMenu on the browser's native
// popover API (top layer: never clipped by a scrolling pane; Esc and outside
// click dismiss for free; focus returns to the trigger when a popover holding
// focus closes). Placement is the pure placeFloating() in ./lib, applied when
// the panel opens. No Radix: the D-U1 revisit clause allows one only when a
// primitive is costly to build accessibly by hand, and positioning plus single-
// level menus are covered natively here. Nested menus are not offered.

import * as React from "react";
import { cx, floatingClass, positionFloating, rovingIndex, type Align, type Side } from "./lib";
import { motion } from "../tokens";

type PopoverEl = HTMLElement & {
  showPopover?: () => void;
  hidePopover?: () => void;
  matches(selector: string): boolean;
};

function safeShow(el: PopoverEl | null) {
  if (el && typeof el.showPopover === "function" && !el.matches(":popover-open")) el.showPopover();
}
function safeHide(el: PopoverEl | null) {
  if (el && typeof el.hidePopover === "function" && el.matches(":popover-open")) el.hidePopover();
}

function useDomId(prefix: string): string {
  return `${prefix}${React.useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
}

// ─── Tooltip ────────────────────────────────────────────────────────────────

export type TooltipEvent = "focus" | "blur" | "pointerenter" | "pointerleave" | "escape";

/** Tooltip visibility rule (WCAG 1.4.13: shown on hover AND focus, Esc hides). */
export function tooltipNext(_open: boolean, event: TooltipEvent): boolean {
  return event === "focus" || event === "pointerenter";
}

export interface TooltipProps {
  /** Short text. Never the only place information lives. */
  content: string;
  /** One focusable element (a button or link). */
  children: React.ReactElement;
  side?: Side;
  /** Add the text as the trigger's description. Off when it repeats the
   *  trigger's own accessible name (IconButton), so it is not read twice. */
  describe?: boolean;
}

export function Tooltip({ content, children, side = "top", describe = true }: TooltipProps) {
  const id = useDomId("tip");
  const anchor = React.useRef<HTMLSpanElement | null>(null);
  const tip = React.useRef<HTMLSpanElement | null>(null);
  const [open, setOpen] = React.useState(false);
  const timer = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const send = React.useCallback((event: TooltipEvent, delay = 0) => {
    if (timer.current) clearTimeout(timer.current);
    if (delay === 0) setOpen((o) => tooltipNext(o, event));
    else timer.current = setTimeout(() => setOpen((o) => tooltipNext(o, event)), delay);
  }, []);
  React.useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);
  React.useEffect(() => {
    const el = tip.current as PopoverEl | null;
    if (open) {
      safeShow(el);
      if (anchor.current && el) positionFloating(anchor.current, el, side, "center");
      const onKey = (e: KeyboardEvent) => e.key === "Escape" && send("escape");
      document.addEventListener("keydown", onKey);
      return () => document.removeEventListener("keydown", onKey);
    }
    safeHide(el);
  }, [open, side, send]);
  const child = React.Children.only(children) as React.ReactElement<Record<string, unknown>>;
  const existing = child.props["aria-describedby"] as string | undefined;
  return (
    <span
      ref={anchor}
      className="inline-flex"
      onPointerEnter={() => send("pointerenter", motion.slow)}
      onPointerLeave={() => send("pointerleave", motion.fast)}
      onFocus={() => send("focus")}
      onBlur={() => send("blur")}
    >
      {React.cloneElement(child, {
        "aria-describedby": describe ? [existing, id].filter(Boolean).join(" ") : existing,
      })}
      <span
        ref={tip}
        id={id}
        role="tooltip"
        popover="manual"
        onPointerEnter={() => send("pointerenter")}
        onPointerLeave={() => send("pointerleave", motion.fast)}
        className={cx(floatingClass, "max-w-64 px-2 py-1 text-xs text-text-2")}
      >
        {content}
      </span>
    </span>
  );
}

// ─── Popover ────────────────────────────────────────────────────────────────

export interface PopoverProps {
  /** Accessible name of the panel (role="dialog", non-modal). */
  label: string;
  /** Text (or nodes) of the trigger button. */
  trigger: React.ReactNode;
  children: React.ReactNode;
  side?: Side;
  align?: Align;
  triggerClassName?: string;
  testId?: string;
}

const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

export function Popover({ label, trigger, children, side = "bottom", align = "start", triggerClassName, testId }: PopoverProps) {
  const id = useDomId("pop");
  const btn = React.useRef<HTMLButtonElement | null>(null);
  const [open, setOpen] = React.useState(false);
  const onToggle = (e: React.SyntheticEvent<HTMLDivElement>) => {
    const isOpen = (e.nativeEvent as unknown as { newState?: string }).newState === "open";
    setOpen(isOpen);
    const panel = e.currentTarget;
    if (isOpen && btn.current) {
      positionFloating(btn.current, panel, side, align);
      (panel.querySelector<HTMLElement>(FOCUSABLE) ?? panel).focus();
    }
  };
  return (
    <>
      <button
        ref={btn}
        type="button"
        className={cx("btn", triggerClassName)}
        popoverTarget={id}
        aria-expanded={open}
        aria-controls={id}
        data-testid={testId}
      >
        {trigger}
      </button>
      <div
        id={id}
        popover="auto"
        role="dialog"
        aria-label={label}
        tabIndex={-1}
        onToggle={onToggle}
        className={cx(floatingClass, "w-max max-w-80 p-3 text-sm")}
      >
        {children}
      </div>
    </>
  );
}

// ─── DropdownMenu ───────────────────────────────────────────────────────────

export interface MenuItem {
  id: string;
  label: string;
  onSelect: () => void;
  disabled?: boolean;
  /** Why it is disabled, shown on hover/focus (rule 3). */
  disabledReason?: string;
  /** Destructive action ink. */
  danger?: boolean;
  /** Display-only shortcut hint, e.g. "⌘K". */
  shortcut?: string;
}

export interface DropdownMenuProps {
  /** Accessible name of the menu. */
  label: string;
  trigger: React.ReactNode;
  items: MenuItem[];
  align?: Align;
  triggerClassName?: string;
  testId?: string;
}

/** Menu keys beyond roving focus: Tab closes the menu (APG); others ignored. */
export function menuKeyAction(key: string): "close" | null {
  return key === "Tab" ? "close" : null;
}

export function DropdownMenu({ label, trigger, items, align = "start", triggerClassName, testId }: DropdownMenuProps) {
  const id = useDomId("menu");
  const btn = React.useRef<HTMLButtonElement | null>(null);
  const panel = React.useRef<HTMLDivElement | null>(null);
  const refs = React.useRef<Array<HTMLButtonElement | null>>([]);
  const [open, setOpen] = React.useState(false);
  const pendingFocus = React.useRef<"first" | "last">("first");
  const disabled = items.map((i) => Boolean(i.disabled));
  const focusAt = (i: number | null) => {
    if (i !== null) refs.current[i]?.focus();
  };
  const onToggle = (e: React.SyntheticEvent<HTMLDivElement>) => {
    const isOpen = (e.nativeEvent as unknown as { newState?: string }).newState === "open";
    setOpen(isOpen);
    if (isOpen && btn.current) {
      positionFloating(btn.current, e.currentTarget, "bottom", align);
      focusAt(rovingIndex(pendingFocus.current === "first" ? "Home" : "End", -1, disabled, "vertical"));
      pendingFocus.current = "first";
    }
  };
  const onTriggerKey = (e: React.KeyboardEvent) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    pendingFocus.current = e.key === "ArrowUp" ? "last" : "first";
    safeShow(panel.current as PopoverEl | null);
  };
  const onMenuKey = (e: React.KeyboardEvent) => {
    if (menuKeyAction(e.key) === "close") {
      safeHide(panel.current as PopoverEl | null);
      return;
    }
    const current = refs.current.findIndex((el) => el === document.activeElement);
    const next = rovingIndex(e.key, current, disabled, "vertical");
    if (next === null) return;
    e.preventDefault();
    focusAt(next);
  };
  return (
    <>
      <button
        ref={btn}
        type="button"
        className={cx("btn", triggerClassName)}
        popoverTarget={id}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={id}
        onKeyDown={onTriggerKey}
        data-testid={testId}
      >
        {trigger}
      </button>
      <div
        ref={panel}
        id={id}
        popover="auto"
        role="menu"
        aria-label={label}
        onToggle={onToggle}
        onKeyDown={onMenuKey}
        // Display only while open: an author `display` would beat the browser's
        // [popover]:not(:popover-open){display:none} and leave a closed menu showing.
        className={cx(floatingClass, "min-w-44 gap-0.5 p-1 [&:popover-open]:grid")}
      >
        {items.map((item, i) => (
          <button
            key={item.id}
            ref={(el) => {
              refs.current[i] = el;
            }}
            type="button"
            role="menuitem"
            tabIndex={-1}
            aria-disabled={item.disabled || undefined}
            title={item.disabled ? item.disabledReason : undefined}
            onClick={() => {
              if (item.disabled) return;
              safeHide(panel.current as PopoverEl | null);
              item.onSelect();
            }}
            className={cx(
              "flex min-h-7 w-full cursor-pointer items-center justify-between gap-4 rounded-sm border-0 bg-transparent px-2 text-left text-sm",
              "hover:bg-panel-2 focus-visible:bg-panel-2",
              item.danger ? "text-danger" : "text-text",
              item.disabled && "cursor-not-allowed opacity-55",
            )}
            style={{ font: "inherit", outlineOffset: -2 }}
          >
            <span>{item.label}</span>
            {item.shortcut ? (
              <kbd aria-hidden="true" className="text-xs text-muted">
                {item.shortcut}
              </kbd>
            ) : null}
          </button>
        ))}
      </div>
    </>
  );
}
