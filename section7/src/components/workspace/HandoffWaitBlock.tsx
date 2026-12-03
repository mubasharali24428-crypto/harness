"use client";

// E7 — handoff waits as plain blocks on the run page (presentation only).

import * as React from "react";
import { Button } from "@/components/ui";
import { getRoster } from "../../../app/projects/[projectId]/runs/[runId]/collabApi";

export function HandoffWaitBlock({
  runId,
  token,
  selfId,
  refreshKey,
  onOpenAdvanced,
}: {
  runId: string;
  token: string;
  selfId: string | null;
  refreshKey: unknown;
  onOpenAdvanced?: () => void;
}) {
  const [handoff, setHandoff] = React.useState<{ id: string; from: string; to: string } | null>(null);

  React.useEffect(() => {
    let alive = true;
    void getRoster(runId, token)
      .then((roster) => alive && setHandoff(roster.pendingHandoff ?? null))
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [runId, token, refreshKey]);

  if (!handoff || !selfId) return null;

  const nudge = onOpenAdvanced ? (
    <Button type="button" size="sm" variant="secondary" onClick={onOpenAdvanced}>
      Remind in Advanced
    </Button>
  ) : null;

  if (handoff.to === selfId) {
    return (
      <section className="ws-handoff-wait" data-testid="handoff-wait-block" role="status">
        <p>
          <strong>{handoff.from}</strong> offered you the lead. Accept or decline in Advanced.
        </p>
        {nudge}
      </section>
    );
  }
  if (handoff.from === selfId) {
    return (
      <section className="ws-handoff-wait" data-testid="handoff-wait-block" role="status">
        <p>
          Waiting for <strong>{handoff.to}</strong> to accept the lead. You stay in charge until they do.
        </p>
        {nudge}
      </section>
    );
  }
  return (
    <section className="ws-handoff-wait" data-testid="handoff-wait-block" role="status">
      <p>
        Handoff pending from <strong>{handoff.from}</strong> to <strong>{handoff.to}</strong>.
      </p>
    </section>
  );
}