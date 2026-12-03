"use client";

// E7 — plain block when collaboration approvals are waiting on the leader.

import * as React from "react";
import { Button } from "@/components/ui";
import { listApprovals, getRoster, type Approval } from "../../../app/projects/[projectId]/runs/[runId]/collabApi";

export function LeaderWaitBlock({
  runId,
  token,
  refreshKey,
  onOpenAdvanced,
}: {
  runId: string;
  token: string;
  refreshKey: unknown;
  onOpenAdvanced?: () => void;
}) {
  const [leader, setLeader] = React.useState<string | null>(null);
  const [pending, setPending] = React.useState<Approval[]>([]);

  React.useEffect(() => {
    let alive = true;
    void Promise.all([getRoster(runId, token), listApprovals(runId, token)])
      .then(([roster, approvals]) => {
        if (!alive) return;
        setLeader(roster.leader ?? null);
        setPending(approvals.approvals.filter((a) => a.state === "pending"));
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [runId, token, refreshKey]);

  if (pending.length === 0) return null;
  const name = leader ?? "the leader";
  return (
    <section className="ws-leader-wait" data-testid="leader-wait-block" role="status">
      <p>
        Waiting for <strong>{name}</strong> to decide {pending.length} request{pending.length === 1 ? "" : "s"}.
      </p>
      {onOpenAdvanced ? (
        <Button type="button" size="sm" variant="secondary" onClick={onOpenAdvanced}>
          Remind in Advanced
        </Button>
      ) : (
        <p className="ws-diff-note">Open Advanced to see the full approval queue.</p>
      )}
    </section>
  );
}