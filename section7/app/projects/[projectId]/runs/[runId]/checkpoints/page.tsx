"use client";

// M12-G9 (first slice): linkable home for a run's checkpoint snapshots.
// Client page because the session token lives in localStorage (same model as
// the rest of the working area).

import { useEffect, useState, use } from "react";
import { useRouter } from "next/navigation";
import { loadSession } from "@/lib/auth";
import AppShell from "@/components/AppShell";
import { CheckpointsPanel } from "@/components/CheckpointsPanel";
import { LoadingState } from "@/components/States";

export default function CheckpointsPage({
  params,
}: {
  params: Promise<{ projectId: string; runId: string }>;
}) {
  const router = useRouter();
  const { projectId, runId } = use(params);
  const [token, setToken] = useState<string | null>(null);

  useEffect(() => {
    const session = loadSession();
    if (!session) {
      router.push("/");
      return;
    }
    setToken(session.token);
  }, [router]);

  return (
    <AppShell active="/runs" runId={runId}>
      <p><a className="ws-foot-link" href={`/projects/${projectId}/runs/${runId}?pane=evidence`}>← Back to the run</a></p>
      <h1 style={{ fontSize: 18, marginBottom: 16 }} data-testid="checkpoints-page">
        Checkpoints{" "}
        <span style={{ color: "var(--muted)", fontWeight: 400 }}>· run {runId}</span>
      </h1>
      {!token ? <LoadingState label="Loading session…" rows={2} /> : (
        <CheckpointsPanel projectId={projectId} token={token} />
      )}
    </AppShell>
  );
}
