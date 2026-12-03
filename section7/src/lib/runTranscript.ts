// E3 — pure helpers for the live run transcript. Everything here reads facts
// already present in the run aggregate; no sample data and no invented events.
import type { AggregateStepInput, TimelineStep } from "./runTimeline";
import { formatMoneyUsd } from "./format";

export interface DenialFact {
  id: string;
  tool: string | null;
  path: string | null;
  reason: string | null;
  /** The aggregate never carries the gate's alternative or scopeRequest. */
  alternative: null;
}

/** A failed tool step is a denial block: what was refused and why, in words. */
export function denialsFromSteps(blocks: TimelineStep[], steps: AggregateStepInput[]): DenialFact[] {
  const bySeq = new Map(steps.map((s) => [s.seq, s]));
  return blocks.flatMap((b) => {
    if (b.status !== "failed") return [];
    const step = bySeq.get(b.seq);
    const detail = step?.detail ?? {};
    const ok = detail.ok;
    if (ok !== false && !step?.reason && !detail.error) return [];
    const reason = (typeof detail.error === "string" && detail.error) ||
      (typeof step?.reason === "string" && step.reason) || null;
    const path = typeof detail.path === "string" ? detail.path : null;
    const tool = typeof detail.name === "string" ? detail.name : null;
    return [{ id: b.id, tool, path, reason, alternative: null }];
  });
}

export interface ActivityFact {
  activity: string;
  elapsed: string | null;
  spend: string;
  live: boolean;
}

/** What the agent is doing now, from the latest recorded step and the meter. */
export function workingActivity(
  state: string,
  lastLabel: string | null,
  startedAt: string | null,
  costUsd: number | null | undefined,
): ActivityFact {
  const settled = /^(done|completed|stopped|cancelled|failed|pr_opened)$/i.test(state);
  const activity = settled
    ? "Run finished — read the verdict below"
    : lastLabel ?? "Waiting for the agent’s first recorded step";
  let elapsed: string | null = null;
  if (startedAt) {
    const ms = Date.now() - Date.parse(startedAt);
    if (Number.isFinite(ms) && ms >= 0) elapsed = ms < 60_000 ? `${Math.floor(ms / 1000)}s` : `${Math.floor(ms / 60_000)}m`;
  }
  return { activity, elapsed, spend: formatMoneyUsd(costUsd ?? null), live: !settled };
}

/** Whole seconds left before a scheduled reconnect attempt. */
export function countdownSeconds(ms: number): number {
  return Math.max(0, Math.ceil(ms / 1000));
}

/** Follow stays on only while the reader is at the bottom of the transcript. */
export function nearBottom(scrollTop: number, clientHeight: number, scrollHeight: number, slack = 48): boolean {
  return scrollHeight - scrollTop - clientHeight <= slack;
}
