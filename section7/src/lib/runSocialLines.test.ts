import { describe, expect, it } from "vitest";
import { planApprovalSocialLines } from "./runSocialLines";

describe("planApprovalSocialLines", () => {
  it("turns plan_approved steps into readable lines", () => {
    const lines = planApprovalSocialLines([
      { seq: 1, type: "plan_approved", ts: "2026-12-01T12:00:00Z", detail: { approvedBy: "Sara" } },
      { seq: 2, type: "tool_call", ts: "2026-12-01T12:01:00Z" },
    ]);
    expect(lines).toHaveLength(1);
    expect(lines[0].text).toBe("Sara approved the plan");
  });
});