// ui/lib — shared helpers for the E1 primitives. Pure functions only, so the
// keyboard and placement rules are unit-tested without a DOM (this repo's vitest
// runs in node; see tests/unit/uiE1Primitives.test.tsx).

/** Join class names, skipping falsy parts (no clsx dependency, D-U1 amendment). */
export function cx(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

/**
 * Roving-focus step for tablists and menus (WAI-ARIA APG).
 *
 * @param key       KeyboardEvent.key
 * @param current   index that has focus now (-1 when none)
 * @param disabled  one flag per item; disabled items are skipped
 * @param orientation "horizontal" uses ←/→, "vertical" uses ↑/↓
 * @returns the next index, or null when the key is not a navigation key
 *          (callers then leave the event alone). Movement wraps.
 */
export function rovingIndex(
  key: string,
  current: number,
  disabled: boolean[],
  orientation: "horizontal" | "vertical",
): number | null {
  const n = disabled.length;
  const enabled = disabled.map((d, i) => (d ? -1 : i)).filter((i) => i >= 0);
  if (enabled.length === 0) return null;
  const prevKey = orientation === "horizontal" ? "ArrowLeft" : "ArrowUp";
  const nextKey = orientation === "horizontal" ? "ArrowRight" : "ArrowDown";
  if (key === "Home") return enabled[0];
  if (key === "End") return enabled[enabled.length - 1];
  if (key !== prevKey && key !== nextKey) return null;
  const step = key === nextKey ? 1 : -1;
  for (let k = 1; k <= n; k += 1) {
    const i = (((current < 0 ? (step > 0 ? -1 : 0) : current) + step * k) % n + n) % n;
    if (!disabled[i]) return i;
  }
  return null;
}

export interface Rect {
  top: number;
  left: number;
  width: number;
  height: number;
}

export type Side = "top" | "bottom";
export type Align = "start" | "center" | "end";

/**
 * Where to put a floating panel (tooltip, popover, menu) next to its trigger.
 * Prefers `side`, flips to the other side when the panel does not fit, then
 * clamps inside the viewport with an 8-px margin. Coordinates are viewport
 * (position: fixed), which is what top-layer popovers use.
 */
export function placeFloating(
  trigger: Rect,
  panel: { width: number; height: number },
  viewport: { width: number; height: number },
  side: Side = "bottom",
  align: Align = "start",
  gap = 6,
): { top: number; left: number; side: Side } {
  const margin = 8;
  const below = trigger.top + trigger.height + gap;
  const above = trigger.top - gap - panel.height;
  const fitsBelow = below + panel.height <= viewport.height - margin;
  const fitsAbove = above >= margin;
  let finalSide: Side = side;
  if (side === "bottom" && !fitsBelow && fitsAbove) finalSide = "top";
  if (side === "top" && !fitsAbove && fitsBelow) finalSide = "bottom";
  let top = finalSide === "bottom" ? below : above;
  let left =
    align === "start"
      ? trigger.left
      : align === "end"
        ? trigger.left + trigger.width - panel.width
        : trigger.left + trigger.width / 2 - panel.width / 2;
  left = Math.min(Math.max(left, margin), Math.max(margin, viewport.width - margin - panel.width));
  top = Math.min(Math.max(top, margin), Math.max(margin, viewport.height - margin - panel.height));
  return { top: Math.round(top), left: Math.round(left), side: finalSide };
}

/** Position a shown top-layer element next to its anchor (browser only). */
export function positionFloating(anchor: HTMLElement, panel: HTMLElement, side: Side, align: Align): void {
  const r = anchor.getBoundingClientRect();
  const p = panel.getBoundingClientRect();
  const { top, left, side: s } = placeFloating(
    { top: r.top, left: r.left, width: r.width, height: r.height },
    { width: p.width, height: p.height },
    { width: window.innerWidth, height: window.innerHeight },
    side,
    align,
  );
  panel.style.top = `${top}px`;
  panel.style.left = `${left}px`;
  panel.dataset.side = s;
}

/** Shared face of every floating surface: top-layer, elevation, entry motion. */
export const floatingClass =
  "fixed m-0 inset-auto rounded-sm border border-border bg-panel text-text shadow-popover " +
  "transition-[opacity,transform] duration-180 ease-enter " +
  "starting:opacity-0 starting:-translate-y-1";
