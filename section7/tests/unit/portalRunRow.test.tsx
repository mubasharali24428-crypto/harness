// T2 copy sweep: the portal run row shows a relative time inside a <time>
// element whose tooltip carries the exact moment; an unparseable timestamp
// stays an honest em dash, never "Invalid Date". Node-env: rendered with
// react-dom/server, same protocol as runDetailPage.test.tsx.
import { describe, expect, it } from "vitest";
import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { PortalRunRow } from "../../app/portal/portalRunRow";
import type { RunDto } from "../../app/runs/runsApi";

const NOW = Date.parse("2026-08-23T17:00:00Z");

function run(partial: Partial<RunDto> = {}): RunDto {
  return {
    id: "run-1",
    projectId: "proj-1",
    goal: "Ship the thing",
    status: "executing",
    createdAt: "2026-08-23T15:00:00Z",
    startedAt: null,
    finishedAt: null,
    ...partial,
  };
}

function html(r: RunDto): string {
  return renderToStaticMarkup(<PortalRunRow projectId="proj-1" run={r} now={NOW} />);
}

describe("PortalRunRow", () => {
  it("renders the relative time in a <time> with the exact moment as tooltip", () => {
    const out = html(run());
    expect(out).toContain('dateTime="2026-08-23T15:00:00Z"');
    expect(out).toContain("2 hours ago");
    expect(out).toMatch(/title="[^"]*2026[^"]*"/);
    expect(out).not.toContain("Invalid Date");
  });

  it("keeps the report link, title and plain status label", () => {
    const out = html(run());
    expect(out).toContain('href="/projects/proj-1/runs/run-1/report"');
    expect(out).toContain("Ship the thing");
    expect(out).toContain("Working");
    expect(out).not.toContain("executing");
  });

  it("shows an em dash for an unparseable timestamp instead of a fake date", () => {
    const out = html(run({ createdAt: "not-a-date" }));
    expect(out).toContain(">—</time>");
    expect(out).not.toContain("Invalid Date");
  });
});
