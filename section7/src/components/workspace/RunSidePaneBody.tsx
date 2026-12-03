// Run workspace — right-pane sections (Diff, Plan, Terminal, Evidence, Advanced).

import { WorkingArea } from "@/components/WorkingArea";
import { ChangeReview } from "@/components/ChangeReview";
import { ReviewPane } from "@/components/workspace/ReviewPane";
import { RunEvidence } from "@/components/workspace/RunEvidence";
import { showChangeReview, type DiffScope } from "@/lib/diffScope";
import type { RunView } from "@/components/workspace/useRun";
import type { PaneId } from "@/components/workspace/panes";
import { ScopeRequestSection } from "../../../app/projects/[projectId]/runs/[runId]/scopeRequestSection";
import { SynthesisSection } from "../../../app/projects/[projectId]/runs/[runId]/synthesisPanel";
import { RunDetailAggregate } from "../../../app/projects/[projectId]/runs/[runId]/runDetailAggregate";
import { SessionSixWorkbench } from "../../../app/projects/[projectId]/runs/[runId]/sessionSixWorkbench";
export function RunSidePaneBody({
  pane,
  view,
  agg,
  token,
  role,
  projectId,
  runId,
  diffScope,
  setDiffScope,
  stagedPending,
  scopePath,
  setScopePath,
  terminal,
}: {
  pane: PaneId;
  view: RunView;
  agg: NonNullable<RunView["agg"]>;
  token: string;
  role: string;
  projectId: string;
  runId: string;
  diffScope: DiffScope | null;
  setDiffScope: (s: DiffScope | null) => void;
  stagedPending: boolean;
  scopePath: string | null;
  setScopePath: (p: string | null) => void;
  terminal: boolean;
}) {
  return (
    <>
      {pane === "diff" && (
        <>
          <ReviewPane view={view} token={token} role={role} projectId={projectId} runKey={runId}
            onDiffScopeChange={setDiffScope} />
          {showChangeReview(pane, diffScope) && (
            <ChangeReview projectId={projectId} token={token} quietWhenEmpty={Boolean(agg.prId)} />
          )}
        </>
      )}

      {pane === "plan" && (
        <SessionSixWorkbench runId={runId} token={token} />
      )}

      {pane === "terminal" && (
        <>
          <WorkingArea projectId={projectId} runId={runId} stagedPending={stagedPending}
            onScopeRequest={setScopePath} />
          {scopePath !== null && (
            <ScopeRequestSection runId={runId} token={token} requestedPath={scopePath}
              onClose={() => setScopePath(null)} />
          )}
        </>
      )}

      {pane === "evidence" && (
        <>
          <RunEvidence agg={agg} token={token} />
          <RunDetailAggregate agg={agg} now={Date.now()} conn={view.stale ? "reconnecting" : "polling"}
            timelineLive={!terminal} />
          <SynthesisSection runId={runId} token={token} />
          <p className="ws-evidence-links">
            <a className="ws-foot-link" href={`/projects/${projectId}/runs/${runId}/report`}>Read-only report →</a>
            <a className="ws-foot-link" href={`/projects/${projectId}/runs/${runId}/checkpoints`}>Checkpoints →</a>
            <a className="ws-foot-link" href={`/projects/${projectId}/tree`}>Repository files →</a>
            <a className="ws-foot-link" href={`/projects/${projectId}/planning`}>Assignment planning →</a>
          </p>
        </>
      )}

    </>
  );
}