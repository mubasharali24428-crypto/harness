// T2 copy sweep: one portal run row. Presentational only (no hooks or fetch),
// so the timestamp rendering is unit-testable with react-dom/server, same
// protocol as RunDetailAggregate. The visible time is relative; the exact
// moment stays reachable in the <time> tooltip.
// Classic JSX transform (vitest/esbuild) needs React in scope for .tsx;
// Next's compiler accepts this import too, so one source fits both.
import * as React from "react";
import { formatDateTime, formatRelative } from "@/lib/intl";
import { runRowTitle } from "@/components/workspace/runRows";
import { stateLabel, type RunDto } from "../runs/runsApi";

export function PortalRunRow({ projectId, run, now }: { projectId: string; run: RunDto; now: number }) {
  return (
    <li>
      <a href={`/projects/${projectId}/runs/${run.id}/report`}>{runRowTitle(run.goal)}</a>
      {" · "}{stateLabel(run.status)}{" · "}
      <time dateTime={run.createdAt} title={formatDateTime(run.createdAt)}>
        {formatRelative(run.createdAt, now)}
      </time>
    </li>
  );
}
