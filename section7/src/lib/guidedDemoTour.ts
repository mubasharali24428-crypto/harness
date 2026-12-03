// E6 — five-step guided overlay for the canned demo run (?demo=1).

import type { PaneId } from "@/components/workspace/panes";

export const GUIDED_DEMO_DISMISSED_KEY = "harness.guidedDemo.dismissed";

export type GuidedDemoStepId = "plan" | "denial" | "diff" | "verdict" | "cost";

export interface GuidedDemoStep {
  id: GuidedDemoStepId;
  title: string;
  body: string;
  /** Primary element to scroll into view (data-testid). */
  targetTestId: string;
  /** Open this side pane when the step is shown, if set. */
  pane: PaneId | null;
}

export const GUIDED_DEMO_STEPS: readonly GuidedDemoStep[] = [
  {
    id: "plan",
    title: "Plan gate",
    body: "Nothing runs until a person approves the plan. The pinned plan above the composer is where approve, edit, and reject live.",
    targetTestId: "plan-pin",
    pane: null,
  },
  {
    id: "denial",
    title: "A refusal in the transcript",
    body: "When the sandbox refuses an action, it appears as its own block — what was refused, why, and any alternative the gate offered.",
    targetTestId: "denial-block",
    pane: null,
  },
  {
    id: "diff",
    title: "The pull-request diff",
    body: "Review the changed files, mark them read, and comment. This pane is the same surface a reviewer uses on a real run.",
    targetTestId: "preview-diff",
    pane: "diff",
  },
  {
    id: "verdict",
    title: "Verdict — recorded facts",
    body: "Every line is something the services recorded. “Not recorded” is not a pass — it is honesty about missing telemetry.",
    targetTestId: "preview-verdict-section",
    pane: "diff",
  },
  {
    id: "cost",
    title: "Metered spend",
    body: "Spend is taken from the cost ledger for this run. The estimate is the plan’s guess, not a bill.",
    targetTestId: "run-spend",
    pane: null,
  },
] as const;

export function guidedDemoDismissed(): boolean {
  if (typeof window === "undefined") return true;
  try {
    return window.localStorage.getItem(GUIDED_DEMO_DISMISSED_KEY) === "1";
  } catch {
    return false;
  }
}

export function dismissGuidedDemo(): void {
  try {
    window.localStorage.setItem(GUIDED_DEMO_DISMISSED_KEY, "1");
  } catch {
    // Private mode: tour may reappear — acceptable.
  }
}

export function clampStepIndex(index: number): number {
  if (index < 0) return 0;
  if (index >= GUIDED_DEMO_STEPS.length) return GUIDED_DEMO_STEPS.length - 1;
  return index;
}