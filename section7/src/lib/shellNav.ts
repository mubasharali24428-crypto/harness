// E2 shell helpers — pure functions over the loaded run list and per-viewer
// storage, so search, keyboard movement, unread and pane width can be tested
// without a DOM or a browser.
import type { RunDto } from "../../app/runs/runsApi";
import { stateLabel } from "../../app/runs/runsApi";

/** Client-side search over runs ALREADY LOADED (never a server call). */
export function searchRuns(runs: RunDto[], query: string): RunDto[] {
  const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (terms.length === 0) return runs;
  return runs.filter((run) => {
    const haystack = [run.goal ?? "", run.id, stateLabel(run.status), run.projectId].join(" ").toLowerCase();
    return terms.every((term) => haystack.includes(term));
  });
}

/** Honest empty state: says how many loaded runs were searched. */
export function searchEmptyText(searched: number): string {
  return `Searched ${searched} loaded runs — no match. Search is local to the runs already on screen.`;
}

/** j/k moves focus through the visible rows and stops at the ends. */
export function stepRowIndex(current: number, key: string, count: number): number {
  if (count === 0) return -1;
  if (key === "j") return Math.min(count - 1, current + 1);
  if (key === "k") return Math.max(0, current - 1);
  return current;
}

/** Unread = a client event timestamp newer than this viewer's last visit. */
export function unreadRunIds(
  runs: RunDto[],
  lastEvents: Record<string, string>,
  lastViewed: Record<string, string>,
): string[] {
  return runs
    .filter((run) => {
      const event = lastEvents[run.id];
      const viewed = lastViewed[run.id] ?? "";
      return typeof event === "string" && event.length > 0 && event > viewed;
    })
    .map((run) => run.id);
}

/** Right-pane width is stored per viewer; clamp to a usable range. */
export const PANE_MIN = 320;
export const PANE_MAX = 720;
export const PANE_DEFAULT = 460;
export function clampPaneWidth(value: unknown): number {
  const n = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(n)) return PANE_DEFAULT;
  return Math.min(PANE_MAX, Math.max(PANE_MIN, Math.round(n)));
}
