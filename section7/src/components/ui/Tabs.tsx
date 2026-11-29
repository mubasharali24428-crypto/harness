// ui/Tabs — E1. Two shapes, because they mean different things to assistive tech:
//   • Tabs: ARIA tablist for panels on ONE page. Roving tabindex, ←/→/Home/End
//     move and select (automatic activation, APG), only the active tab is a Tab stop.
//   • TabNav: the same look for links to SEPARATE pages (settings sections). It
//     is a <nav> with aria-current, not a tablist, so it never lies about panels.

import * as React from "react";
import Link from "next/link";
import { cx, rovingIndex } from "./lib";

const tabClass = cx(
  "inline-flex min-h-6 cursor-pointer items-center border-0 bg-transparent px-3 py-1.5 text-sm text-muted no-underline",
  "transition-colors duration-120 ease-enter hover:text-text",
  "aria-selected:text-text aria-selected:shadow-[inset_0_-2px_0_var(--text)]",
  "aria-[current=page]:text-text aria-[current=page]:shadow-[inset_0_-2px_0_var(--text)]",
  "disabled:cursor-not-allowed disabled:opacity-55",
);

const listClass = "flex flex-wrap gap-1 border-b border-border-soft";

export interface TabItem {
  id: string;
  label: string;
  panel: React.ReactNode;
  disabled?: boolean;
}

export interface TabsProps {
  /** Accessible name of the tablist. */
  label: string;
  items: TabItem[];
  value?: string;
  defaultValue?: string;
  onValueChange?: (id: string) => void;
  className?: string;
}

export function Tabs({ label, items, value, defaultValue, onValueChange, className }: TabsProps) {
  const [inner, setInner] = React.useState(defaultValue ?? items.find((t) => !t.disabled)?.id);
  const active = value ?? inner;
  const refs = React.useRef<Array<HTMLButtonElement | null>>([]);
  const base = React.useId().replace(/[^a-zA-Z0-9_-]/g, "");
  const select = (id: string) => {
    if (value === undefined) setInner(id);
    onValueChange?.(id);
  };
  const onKeyDown = (e: React.KeyboardEvent) => {
    const current = items.findIndex((t) => t.id === active);
    const next = rovingIndex(e.key, current, items.map((t) => Boolean(t.disabled)), "horizontal");
    if (next === null) return;
    e.preventDefault();
    refs.current[next]?.focus();
    select(items[next].id);
  };
  return (
    <div className={className}>
      <div role="tablist" aria-label={label} className={listClass} onKeyDown={onKeyDown}>
        {items.map((t, i) => (
          <button
            key={t.id}
            ref={(el) => {
              refs.current[i] = el;
            }}
            type="button"
            role="tab"
            id={`${base}-tab-${t.id}`}
            aria-selected={t.id === active}
            aria-controls={`${base}-panel-${t.id}`}
            tabIndex={t.id === active ? 0 : -1}
            disabled={t.disabled}
            onClick={() => select(t.id)}
            className={tabClass}
            style={{ font: "inherit" }}
          >
            {t.label}
          </button>
        ))}
      </div>
      {items.map((t) => (
        <div
          key={t.id}
          role="tabpanel"
          id={`${base}-panel-${t.id}`}
          aria-labelledby={`${base}-tab-${t.id}`}
          hidden={t.id !== active}
          tabIndex={0}
          className="pt-3"
        >
          {t.id === active ? t.panel : null}
        </div>
      ))}
    </div>
  );
}

export interface TabNavProps {
  label: string;
  links: Array<{ href: string; label: string }>;
  /** The current pathname; the matching link gets aria-current="page". */
  current: string | null;
  className?: string;
}

export function TabNav({ label, links, current, className }: TabNavProps) {
  return (
    <nav aria-label={label} className={cx(listClass, className)}>
      {links.map((l) => (
        <Link
          key={l.href}
          href={l.href}
          aria-current={current === l.href ? "page" : undefined}
          className={tabClass}
          // The global a[href] rule (unlayered) colours links with the accent;
          // section links are neutral ink, so the colour is set here.
          style={{ color: current === l.href ? "var(--text)" : "var(--text-2)", textDecoration: "none" }}
        >
          {l.label}
        </Link>
      ))}
    </nav>
  );
}
