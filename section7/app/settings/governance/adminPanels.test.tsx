import * as React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { IDENTITY_BASE } from "@/lib/api";
import { exportAudit, getOrgIntegrations, listAudit, type OrgIntegrationsDto } from "./governanceApi";
import { AuditTable, OrgIntegrationsView } from "./adminPanels";

const ok = (body: unknown) => vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status: 200 }));
afterEach(() => vi.unstubAllGlobals());

const data: OrgIntegrationsDto = {
  orgId: "org-1",
  teams: [
    {
      teamId: "t1", name: "Payments",
      webhooks: [{ id: "w", host: "hooks.example.com", eventTypes: ["run.completed"], active: true }],
      siemSinks: [{ id: "s", label: "Splunk", host: "siem.example.com", state: "blocked", active: true, lastError: "http_500" }],
      runners: [{ id: "r", name: "box", status: "active", confinement: "docker", lastSeenAt: null }],
      githubWriteProjects: [{ id: "p", name: "repo" }],
    },
    { teamId: "t2", name: "Search", webhooks: [], siemSinks: [], runners: [], githubWriteProjects: [] },
  ],
};

describe("org integrations console (part 51.001)", () => {
  it("calls the org route with the id encoded", async () => {
    const f = ok(data);
    vi.stubGlobal("fetch", f);
    await getOrgIntegrations("org/1", "tok");
    expect(f.mock.calls[0][0]).toBe(`${IDENTITY_BASE}/api/v1/orgs/org%2F1/integrations`);
  });

  it("shows every team's webhooks, sinks, runners and GitHub write opt-ins", () => {
    const html = renderToStaticMarkup(<OrgIntegrationsView data={data} />);
    for (const t of ["Payments", "hooks.example.com", "run.completed", "Splunk", "blocked", "http_500",
                     "Runner box", "docker", "GitHub writes enabled on project repo", "Search", "No integrations."]) {
      expect(html).toContain(t);
    }
  });
});

describe("team audit view (part 51.005)", () => {
  it("sends only the filters that are set, on the team audit route", async () => {
    const f = ok({ items: [] });
    vi.stubGlobal("fetch", f);
    await listAudit("tok", { action: "org.", actor: "", targetId: "run 1" });
    expect(f.mock.calls[0][0]).toBe(`${IDENTITY_BASE}/api/v1/audit?limit=100&action=org.&targetId=run+1`);
  });

  it("exports through the audited export route with a cursor", async () => {
    const f = ok({ items: [], nextCursor: 5, hasMore: false });
    vi.stubGlobal("fetch", f);
    await exportAudit("tok", 5);
    expect(f.mock.calls[0][0]).toBe(`${IDENTITY_BASE}/api/v1/audit/export?stream=audit&limit=1000&afterSeq=5`);
  });

  it("shows actor name and role for each row", () => {
    const html = renderToStaticMarkup(<AuditTable rows={[{
      seq: 1, actorMemberId: "m1", actorName: "Alice", actorRole: "admin", actorKind: "member",
      action: "member.removed", targetType: "member", targetId: "m2", ts: "2026-11-29T10:00:00",
    }]} />);
    for (const t of ["Alice", "admin", "member.removed", "member m2", "2026-11-29T10:00:00"]) expect(html).toContain(t);
  });
});
