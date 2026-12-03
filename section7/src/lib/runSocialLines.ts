// E7 — plain multiplayer lines for the run transcript (plan approvals, etc.).

import type { RunStepDto } from "../../app/runs/runsApi";
import { formatRelativeTime } from "./format";

export interface RunSocialLine {
  id: string;
  text: string;
  ts: string | null;
  timeLabel: string;
}

function whoApproved(step: RunStepDto): string {
  const d = step.detail;
  if (d && typeof d.approvedBy === "string" && d.approvedBy.trim()) return d.approvedBy;
  if (d && typeof d.userId === "string" && d.userId.trim()) return d.userId;
  return "Someone";
}

/** Social blocks derived from recorded run steps (server truth only). */
export function planApprovalSocialLines(steps: readonly RunStepDto[], now?: number): RunSocialLine[] {
  return steps
    .filter((s) => s.type === "plan_approved")
    .map((s) => ({
      id: `social-plan-${s.seq}`,
      text: `${whoApproved(s)} approved the plan`,
      ts: s.ts,
      timeLabel: s.ts ? formatRelativeTime(s.ts, now) : "time unknown",
    }));
}