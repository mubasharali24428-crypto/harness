"use client";

// X-21-style severity for PR review risk flags (server-supplied only; no inference).

import { Pill } from "@/components/ui";
import type { StatusTone } from "@/components/tokens";

export interface ReviewRiskRow {
  path: string;
  severity: string;
  reason: string;
}

const TONE: Record<string, StatusTone> = {
  low: "green",
  moderate: "blue",
  medium: "blue",
  elevated: "yellow",
  high: "yellow",
  critical: "red",
};

const ICON: Record<string, string> = {
  low: "○",
  moderate: "◐",
  medium: "◐",
  elevated: "▲",
  high: "▲",
  critical: "■",
};

function toneFor(severity: string): StatusTone {
  return TONE[severity.toLowerCase()] ?? "blue";
}

function iconFor(severity: string): string {
  return ICON[severity.toLowerCase()] ?? "•";
}

export function ReviewRiskGrid({ risks }: { risks: ReviewRiskRow[] }) {
  if (risks.length === 0) return null;
  return (
    <table className="ws-review-risk-grid" data-testid="review-risk-grid">
      <caption>Risky paths the review service flagged</caption>
      <thead>
        <tr>
          <th scope="col">Path</th>
          <th scope="col">Severity</th>
          <th scope="col">Why</th>
        </tr>
      </thead>
      <tbody>
        {risks.map((r) => (
          <tr key={`${r.path}-${r.severity}`}>
            <th scope="row"><code>{r.path}</code></th>
            <td>
              <Pill tone={toneFor(r.severity)} testId="risk-severity">
                <span aria-hidden="true">{iconFor(r.severity)} </span>
                {r.severity}
              </Pill>
            </td>
            <td>{r.reason}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}