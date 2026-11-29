// tokens.ts — design-token source of truth for section7's UI primitives
// (src/components/ui/** and the R1 preview workspace).
//
// R1 (ui-master-prompt §SECTION R1): the final token set; E1 made
// app/tokens.css its single source. This file mirrors the SAME names and the
// compile-time scales (four type sizes, 4px space, radii, motion).
//
// LAYERING (E1): raw values live ONLY in app/tokens.css. This file names the
// colour roles as var() references and mirrors the numeric scales for inline
// styles; src/lib/tokensSource.test.ts fails if a scale here drifts from CSS.

import type { CSSProperties } from "react";

// ─── Color: role names (values live ONLY in app/tokens.css) ─────────────────

/**
 * Colour roles as CSS variables. E1: raw hexes moved to app/tokens.css (the one
 * token source); this map only names them, so inline styles follow the active
 * theme. Keys mirror the CSS custom-property names via {@link cssVar}.
 */
export const colors = {
  /** Page background. */
  bg: "var(--bg)",
  /** Panel surface. */
  panel: "var(--panel)",
  /** Raised controls (inputs, buttons). */
  panel2: "var(--panel-2)",
  /** Hairline borders. */
  border: "var(--border)",
  /** Softer dividing borders. */
  borderSoft: "var(--border-soft)",
  /** Control boundary (checkbox, switch, focusable outline): ≥ 3:1 on surfaces. */
  borderStrong: "var(--border-strong)",
  /** Primary text. */
  text: "var(--text)",
  /** Secondary text on panel. */
  muted: "var(--muted)",
  /** Readable body-on-panel text. */
  text2: "var(--text-2)",
  /** Faint labels and placeholders. */
  faint: "var(--faint)",
  /** The one accent. Primary actions and focus only. */
  accent: "var(--accent)",
  /** Accent on hover. */
  accentHover: "var(--accent-hover)",
  /** Solid accent fill where on-accent text must clear AA. */
  accentStrong: "var(--accent-strong)",
  /** Accent tint. */
  accentSoft: "var(--accent-soft)",
  /** Ink on a solid accent fill. */
  onAccent: "var(--on-accent)",
  /** Success/positive. */
  green: "var(--green)",
  /** Danger/destructive. */
  red: "var(--red)",
  /** Warning/caution. */
  yellow: "var(--yellow)",
  /** Info. */
  blue: "var(--blue)",
} as const;

/** A color role key into {@link colors}. */
export type ColorName = keyof typeof colors;

// ─── Typography ─────────────────────────────────────────────────────────────

export const font = {
  /** Monospace stack — code, paths, terminal output, money only. */
  mono: 'var(--font-mono)',
} as const;

/** Four sizes. Nothing else in the UI may invent a fifth. */
export const fontSize = {
  /** Micro labels: card titles, event meta, pills. */
  xs: 11,
  /** Secondary text, sidebar rows, diff code. */
  sm: 13,
  /** Default body text, run goal, verdict values. */
  md: 15,
  /** Page/section headline. */
  xl: 20,
} as const;

export const fontWeight = {
  regular: 400,
  /** .brand weight. */
  bold: 700,
} as const;

export const letterSpacing = {
  /** Uppercase micro-labels (.card h2): "1px". */
  wide: "1px",
  /** .brand: "2px". */
  wider: "2px",
} as const;

/** Type-size → CSS var bridge for new components (var survives a theme swap). */
export const typeSize = {
  xs: "var(--text-xs)",
  sm: "var(--text-sm)",
  md: "var(--text-md)",
  lg: "var(--text-lg)",
} as const;

// ─── Space scale (px) — observed paddings/gaps/margins across globals.css
//     and page inline styles. Every stop is a value the app already uses. ────

/** The 4px space scale. */
export const space = {
  /** 1px hairlines. */
  px: 1,
  /** 4px: tight gaps, icon spacing. */
  xs: 4,
  /** 8px: default component gap. */
  sm: 8,
  /** 12px: roomy gaps inside a block. */
  md: 12,
  /** 16px: card padding, group separation. */
  lg: 16,
  /** 24px: section separation. */
  xl: 24,
  /** 32px: page gutters. */
  xxl: 32,
  /** Card inner padding. */
  cardPad: 16,
  /** Horizontal padding inside button-like controls. */
  controlPadX: 14,
  /** Sidebar + pane padding. */
  gutter: 16,
  /** Legacy alias for the 24px stop. */
  section: 24,
  /** Legacy alias for the 32px stop. */
  sectionX: 32,
  /** Legacy alias for the 18px mid-card stop still used by existing pages. */
  block: 18,
} as const;

// ─── Radius scale — the three corner treatments the app actually uses ───────

export const radius = {
  /** Inputs, selects, buttons, nav items. */
  md: 6,
  /** Cards, panels, the diff pane. */
  lg: 10,
  /** Pills/chips. */
  pill: 999,
} as const;

// ─── Motion — durations in ms for JS timers (CSS uses --dur-1/2/3) ──────────

export const motion = {
  /** Feedback: hover, press, toggle. */
  fast: 120,
  /** Popovers, menus, tooltips. */
  base: 180,
  /** Sheets, toasts, pane open/close. */
  slow: 240,
} as const;

// ─── Semantic status → color-role mapping ───────────────────────────────────
//
// The app renders state through four pill colors. This is the canonical
// mapping (assembled from runs/page.tsx statusPillClass vocabulary, team
// roles, and billing/keys usage) that <Pill tone=...> consumes.

/** The four status tones Pill understands. */
export type StatusTone = "green" | "red" | "yellow" | "blue";

/** Tone used for each value when a caller passes a raw status string. */
export const statusTones: Record<string, StatusTone> = {
  // Orchestrator AgentState vocabulary (section4 state_machine.py).
  idle: "blue",
  planning: "yellow",
  awaiting_plan_approval: "blue",
  executing: "yellow",
  paused: "yellow",
  awaiting_done_signal: "blue",
  reviewing: "yellow",
  blocked: "red",
  pr_opened: "blue",
  done: "green",
  // Team roster vocabulary.
  admin: "green",
  engineer: "blue",
  viewer: "yellow",
  guest: "red",
  // Invite lifecycle vocabulary (F2a): draft waits on the sender, sent is a
  // live invitation, redeemed is terminal success, expired terminal failure,
  // revoked killed by an admin or superseded by a resend.
  draft: "yellow",
  sent: "blue",
  redeemed: "green",
  expired: "yellow",
  revoked: "red",
};

/**
 * Resolve a semantic tone for an arbitrary status string. Known values map
 * through {@link statusTones}; unknown values degrade to the neutral/info
 * accent rather than crashing — same honest fallthrough the old
 * `rolePillClass[role] ?? "pill blue"` pattern had.
 */
export function toneForStatus(status: string): StatusTone {
  return statusTones[status] ?? "blue";
}

// ─── CSS-var bridge ─────────────────────────────────────────────────────────

/**
 * Reference any token AS a CSS custom property, e.g. `color: cssVar("accent")`
 * → `var(--accent)`. Keeps runtime theming live (globals.css stays the runtime
 * source of truth) while this file remains the compile-time catalog.
 */
export function cssVar(name: ColorName): string {
  return colors[name];
}
