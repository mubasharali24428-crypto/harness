import * as React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { IDENTITY_BASE } from "@/lib/api";
import { getOrgUsage, type OrgUsageDto } from "./billingApi";
import { OrgUsageView } from "./orgUsage";

const usage: OrgUsageDto = {
  orgId: "org-1", window: "this month", totalUsd: 2.5, runCount: 2,
  byTeam: [{ teamId: "t1", name: "Payments", usd: 2.0 }, { teamId: "t2", name: "Search", usd: 0.5 }],
  byWorkspace: [{ workspaceId: "ws-1", usd: 2.0 }, { workspaceId: null, usd: 0.5 }],
  byAgentRole: [{ agentRole: "primary", usd: 2.5 }],
  topRuns: [{ runId: "run-a", teamId: "t1", usd: 2.0 }],
};

afterEach(() => vi.unstubAllGlobals());

describe("org usage (part 57.002/.007)", () => {
  it("calls the org usage route with the org id encoded", async () => {
    const f = vi.fn().mockResolvedValue(new Response(JSON.stringify(usage), { status: 200 }));
    vi.stubGlobal("fetch", f);
    await getOrgUsage("org/1", "tok");
    expect(f.mock.calls[0][0]).toBe(`${IDENTITY_BASE}/api/v1/orgs/org%2F1/usage`);
  });

  it("shows the total and every breakdown an org admin needs", () => {
    const html = renderToStaticMarkup(<OrgUsageView name="Acme" usage={usage} />);
    for (const text of ["Acme", "this month", "By team", "Payments", "Search", "By workspace", "ws-1",
                        "No workspace", "By agent role", "primary", "Most expensive runs", "run-a"]) {
      expect(html).toContain(text);
    }
  });
});
