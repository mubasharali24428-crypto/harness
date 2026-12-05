// Batch 10 N2 draft: the four sharedRunPanel states batch 9 left uncovered.
// Copy next to collab.test.tsx in the snapshot's section7 to run with the main
// checkout's node_modules (no install). Findings stay in this draft / hand-back.
import { afterEach, describe, expect, it, vi } from "vitest";
import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { ApiError } from "@/lib/api";
import { call, type Approval, type Roster } from "./collabApi";
import { deriveCollabView } from "./collabModel";
import { cooldownSeconds, mutationError, pollIntervalMs } from "./realtimeCore";
import { SharedRunView } from "./sharedRunPanel";

afterEach(() => vi.unstubAllGlobals());

const emptyRoster: Roster = { participants: [], leader: null, pendingHandoff: null };
const roster: Roster = {
  participants: [{ userId: "lead", role: "leader" }, { userId: "eng2", role: "participant" }],
  leader: "lead", pendingHandoff: null,
};
const approval = (over: Partial<Approval> = {}): Approval => ({
  id: "a1", runId: "r1", action: "delete", paths: ["src/old.py"], summary: "remove dead module",
  diff: "-import x", digest: "d".repeat(64), state: "pending", requester: "eng2",
  decidedBy: null, decidedAt: null, outcome: null, expiresAt: "2026-10-18T00:00:00Z", ...over,
});

function render(r: Roster, approvals: Approval[] = [], me = "eng2") {
  const view = deriveCollabView(r, approvals, me, true);
  const noop = () => undefined;
  return renderToStaticMarkup(
    <SharedRunView me={me} roster={r} view={view} approvals={approvals} events={[]} error={null}
      busy={false} onApply={noop} onJoin={noop} onClaim={noop} onDecide={noop} onHandoff={noop}
      onHandoffDecision={noop} onRedirect={noop} />,
  );
}

describe("uncovered state: empty roster", () => {
  it("offers Join and names nobody as leader when the roster has no participants", () => {
    const html = render(emptyRoster);
    expect(html).toContain("Join this run");
    expect(html).toContain("No one has joined yet.");
    expect(html).toContain("This run has no session leader yet");
    expect(html).not.toContain("Led by ");
  });
});

describe("uncovered state: leader expired mid-view", () => {
  it("re-derives the blocked reason from 'you decide' to no-leader on the next poll", () => {
    const before = deriveCollabView(roster, [approval()], "lead", true);
    const expired = deriveCollabView({ ...roster, leader: null }, [approval()], "lead", true);
    expect(before.blockedReason).toContain("you decide 1 pending request");
    expect(expired.blockedReason).toContain("the run has no leader to decide");
    expect(expired.isLeader).toBe(false);
    expect(expired.canClaimLeader).toBe(true);
  });
});

describe("uncovered state: socket down / safety poll", () => {
  it("uses the 20 s live poll and the 3 s polling fallback, and refuses a hidden-tab speed-up", () => {
    expect(pollIntervalMs(true, false, () => 0.5)).toBe(20000);
    expect(pollIntervalMs(false, false, () => 0.5)).toBe(3000);
    expect(pollIntervalMs(true, true, () => 0.5)).toBe(30000);
  });
});

describe("uncovered state: rate limit cooldown", () => {
  it("keeps Retry-After from a 429 and disables mutation for that many seconds", async () => {
    const fn = vi.fn(async () => ({
      ok: false, status: 429,
      text: async () => JSON.stringify({ detail: { error: { code: "RATE_LIMITED", message: "slow down" } } }),
      headers: { get: (k: string) => (k.toLowerCase() === "retry-after" ? "12" : null) },
    }));
    vi.stubGlobal("fetch", fn);
    let caught: unknown = null;
    try { await call("/api/v1/orchestrator/runs/r1/leader", "tok"); } catch (e) { caught = e; }
    expect(caught).toBeInstanceOf(ApiError);
    expect((caught as ApiError & { retryAfter?: number }).retryAfter).toBe(12);
    expect(cooldownSeconds(caught)).toBe(12);
    expect(mutationError(caught, () => "fallback")).toMatch(/Wait 12 seconds/);
  });
});
