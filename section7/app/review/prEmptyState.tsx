// M12-E4b (H-001) — honest empty state for the review area. Replaces the old
// dead-end copy ("set harness.prId", "open a PR from an approved run") that
// implied hand-editing localStorage. Kept in its own module (no AppShell /
// next-navigation imports) so node-env vitest can render it via
// react-dom/server, same pattern as app/dashboard/planGate.test.tsx.
import * as React from "react";
import Link from "next/link";

/** The one honest sentence. Exported so tests assert on the EXACT copy. */
export const PR_PENDING_COPY =
  "No pull request yet — it appears here the moment the agent opens one";

export function PrEmptyState() {
  return (
    <div className="card">
      <h2>Nothing to review yet</h2>
      <p>{PR_PENDING_COPY}.</p>
      <p style={{ marginTop: 8, fontSize: 13 }}>
        Review on a <Link href="/runs">run</Link> — open Diff on the run that opened the pull request.
        This page is for a direct link when you already know the pull request id.
      </p>
    </div>
  );
}
