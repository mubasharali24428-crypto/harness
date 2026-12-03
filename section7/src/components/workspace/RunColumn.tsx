"use client";

// RunColumn — the centre pane's one scrolling column of step blocks. Each block
// collapses to one line (verb, target, duration, cost) and opens to its receipt.
// E3 adds the live working indicator, keyboard movement, denial blocks, and a
// Follow/Jump-to-live pill with a per-run scroll anchor.
import * as React from "react";
import { useEffect, useRef, useState } from "react";
import { VerdictCard, reviewVerdictFacts } from "../../../app/review/verdictCard";
import { planApprovalSocialLines } from "@/lib/runSocialLines";
import { RunSocialFeed } from "./RunSocialFeed";
import { stepsToEvents, groupEvents } from "@/lib/runTimeline";
import { formatTimestamp } from "@/lib/format";
import { denialsFromSteps, nearBottom, workingActivity, type DenialFact } from "@/lib/runTranscript";
import type { RunView } from "./useRun";
import type { PaneId } from "./panes";

/** Receipts that merely restate the verb add no information on the collapsed line. */
function meaningfulReceipt(label: string, receipt: string | null): string | null {
  if (!receipt) return null;
  const restates =
    /^terminal output recorded$/i.test(receipt) ||
    /^diff updated$/i.test(receipt) ||
    label.toLowerCase().startsWith(receipt.toLowerCase());
  return restates ? null : receipt;
}

function blockLine(label: string, receipt: string | null, durationMs: number | null): React.ReactNode {
  return (
    <>
      <span className="ws-step-verb">{label}</span>
      {receipt ? <span className="ws-step-target">{receipt}</span> : null}
      <span className="ws-step-numbers">
        {durationMs !== null ? <span>{durationMs >= 1000 ? (durationMs / 1000).toFixed(1) + "s" : durationMs + "ms"}</span> : null}
      </span>
    </>
  );
}

function durationOf(detail: Record<string, string | number | boolean> | null | undefined): number | null {
  const v = detail?.durationMs;
  return typeof v === "number" && Number.isFinite(v) && v >= 0 ? v : null;
}

export function outcomeLabel(status: string): string {
  switch (status) {
    case "failed": return "Failed";
    case "ok": return "Succeeded";
    case "running": return "In progress";
    default: return "Recorded";
  }
}

export function StepBlock({
  label, receipt, ts, status, durationMs, costNote, open, children,
}: {
  label: string;
  receipt: string | null;
  ts: string | null;
  status: string;
  durationMs: number | null;
  costNote: string | null;
  open?: boolean;
  children?: React.ReactNode;
}) {
  return (
    <details className={"ws-step " + status} open={open} data-outcome={status}>
      <summary className="ws-step-line">
        {blockLine(label, receipt, durationMs)}
        {status === "failed" || status === "running" ? (
          <span className="ws-step-outcome" data-outcome={status}>{outcomeLabel(status)}</span>
        ) : (
          <span className="sr-only">, {outcomeLabel(status)}</span>
        )}
        <span className="ws-step-ts">{ts ? formatTimestamp(ts).split(",").pop()?.trim() : ""}</span>
      </summary>
      <div className="ws-step-receipt">
        <p><span className="ws-receipt-key">What</span> {label}{receipt ? ": " + receipt : ""}</p>
        {ts ? (
          <p><span className="ws-receipt-key">When</span> {formatTimestamp(ts)}</p>
        ) : (
          <p><span className="ws-receipt-key">When</span> <span className="ws-unknown">not recorded</span></p>
        )}
        <p><span className="ws-receipt-key">Outcome</span> {outcomeLabel(status)}</p>
        {durationMs !== null ? <p><span className="ws-receipt-key">Duration</span> {durationMs} ms</p> : null}
        <p><span className="ws-receipt-key">Cost</span> {costNote ?? <span className="ws-unknown">not recorded per step</span>}</p>
        {children}
      </div>
    </details>
  );
}

/** E3: a refused action is its own block, with the recorded gate reason. */
export function DenialBlock({ denial, onOpenScope }: { denial: DenialFact; onOpenScope?: () => void }) {
  return (
    <section className="ws-denial" aria-label="Refused action" data-testid="denial-block">
      <p><span className="ws-receipt-key">Refused</span> {denial.tool ?? "a tool call"}{denial.path ? " on " + denial.path : ""}</p>
      <p><span className="ws-receipt-key">Gate reason</span> {denial.reason ?? <span className="ws-unknown">not recorded</span>}</p>
      <p>
        <span className="ws-receipt-key">Alternative</span> not recorded in this view — the live event carries the scope request.
        {onOpenScope ? <button type="button" onClick={onOpenScope}>Open scope request</button> : null}
      </p>
    </section>
  );
}

export function RunColumn({
  view,
  hideVerdict = false,
  onOpenPane,
}: {
  view: RunView;
  hideVerdict?: boolean;
  onOpenPane?: (pane: PaneId) => void;
}) {
  const { agg, review, runId } = view;
  // Derived values and hooks before any early return: agg/runId can transition.
  const blocks = React.useMemo(() => (agg ? groupEvents(stepsToEvents(agg.steps)) : []), [agg]);
  const denials = React.useMemo(() => (agg ? denialsFromSteps(blocks, agg.steps) : []), [agg, blocks]);
  const activity = workingActivity(agg?.state ?? "", blocks.at(-1)?.label ?? null, agg?.steps[0]?.ts ?? null, agg?.costUsd);
  const [tick, setTick] = useState(0);
  const [following, setFollowing] = useState(false);
  const [jump, setJump] = useState(false);
  const anchorKey = runId ? "harness.runScroll." + runId : null;

  useEffect(() => {
    if (!activity.live) return;
    const id = window.setInterval(() => setTick((n) => n + 1), 5000);
    return () => window.clearInterval(id);
  }, [activity.live]);

  useEffect(() => {
    if (!anchorKey) return;
    const saved = Number(window.sessionStorage.getItem(anchorKey) ?? "0");
    if (saved > 0) window.scrollTo(0, saved);
    else if (activity.live) setFollowing(true);
    // Anchor is read once per run (E3).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [anchorKey]);

  useEffect(() => {
    if (!following || blocks.length === 0) return;
    requestAnimationFrame(() => window.scrollTo(0, document.documentElement.scrollHeight));
  }, [blocks.length, following]);

  useEffect(() => {
    const onScroll = () => {
      if (!anchorKey) return;
      window.sessionStorage.setItem(anchorKey, String(window.scrollY));
      const atEnd = nearBottom(window.scrollY, window.innerHeight, document.documentElement.scrollHeight);
      setJump(activity.live && !atEnd);
      if (!atEnd) setFollowing(false);
      else if (activity.live) setFollowing(true);
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [anchorKey, activity.live, tick]);

  if (!agg || !runId) return null;
  void tick; // forces the elapsed-time recompute every five seconds
  const finished = /^(pr_opened|done|completed|stopped|cancelled|failed)$/i.test(agg.state);
  const verdict = reviewVerdictFacts(review ?? null, agg);
  const denialById = new Map(denials.map((d) => [d.id, d]));
  const social = planApprovalSocialLines(agg.steps, tick);

  const onStepKey = (e: React.KeyboardEvent<HTMLOListElement>) => {
    const rows = Array.from(e.currentTarget.querySelectorAll<HTMLElement>(".ws-step-line"));
    const current = rows.indexOf(document.activeElement as HTMLElement);
    if (e.key === "ArrowDown" || e.key === "j" || e.key === "ArrowUp" || e.key === "k") {
      e.preventDefault();
      const down = e.key === "ArrowDown" || e.key === "j";
      const next = Math.max(0, Math.min(rows.length - 1, current + (down ? 1 : -1)));
      rows[next]?.focus();
      return;
    }
    if (e.key === "Enter") {
      const details = (document.activeElement as HTMLElement | null)?.closest("details");
      if (details) { e.preventDefault(); details.open = !details.open; }
      return;
    }
    if (e.key.toLowerCase() === "o" && onOpenPane) {
      e.preventDefault();
      onOpenPane("terminal");
    }
  };

  return (
    <div className="ws-column">
      <section className="ws-working" aria-live="polite" data-testid="working-indicator">
        <span className={"ws-dot lg " + agg.state} aria-hidden="true" />
        <span className="ws-working-activity">{activity.activity}</span>
        {activity.elapsed ? <span> · {activity.elapsed} elapsed</span> : null}
        <span> · Spend {activity.spend}</span>
      </section>

      {jump ? (
        <button
          type="button"
          className="ws-jump-live"
          onClick={() => {
            setFollowing(true);
            window.scrollTo(0, document.documentElement.scrollHeight);
          }}
        >
          Jump to live
        </button>
      ) : null}

      <RunSocialFeed lines={social} />

      {blocks.length === 0 ? (
        <p className="ws-empty-note">No steps recorded for this run yet.</p>
      ) : (
        <ol className="ws-steps" onKeyDown={onStepKey}>
          {blocks.map((b) => {
            const first = b.seq;
            const detail = agg.steps.find((s) => s.seq === first)?.detail ?? null;
            const denial = denialById.get(b.id);
            return (
              <li key={b.id} data-outcome={b.status}>
                <StepBlock
                  label={b.label}
                  receipt={meaningfulReceipt(b.label, b.receipt)}
                  ts={b.ts}
                  status={b.status}
                  durationMs={durationOf(detail)}
                  costNote={null}
                  open={false}
                />
                {denial ? <DenialBlock denial={denial} onOpenScope={onOpenPane ? () => onOpenPane("advanced") : undefined} /> : null}
              </li>
            );
          })}
        </ol>
      )}

      {finished && !hideVerdict ? <VerdictCard facts={verdict} /> : null}
    </div>
  );
}
