import { describe, expect, it } from "vitest";
import type { AggregateStepInput, TimelineStep } from "./runTimeline";
import { countdownSeconds, denialsFromSteps, nearBottom, workingActivity } from "./runTranscript";

const block = (seq: number, status: TimelineStep["status"]): TimelineStep => ({
  id: "seq:" + seq, seq, endSeq: seq, type: "tool_result", label: "Tool call",
  ts: "2026-12-03T00:00:00Z", status, receipt: null,
});
const step = (seq: number, detail: Record<string, string | number | boolean>): AggregateStepInput => ({
  seq, type: "tool_result", ts: "2026-12-03T00:00:00Z", detail,
});

describe("E3 transcript helpers", () => {
  it("turns a failed tool step into a denial with the gate reason, never an invented alternative", () => {
    const denial = denialsFromSteps([block(1, "failed"), block(2, "ok")], [
      step(1, { name: "bash", path: "src/a.py", ok: false, error: "not in scope" }),
      step(2, { ok: true }),
    ]);
    expect(denial).toEqual([{
      id: "seq:1", tool: "bash", path: "src/a.py", reason: "not in scope", alternative: null,
    }]);
  });

  it("does not call a plain failure with no ok/reason a denial", () => {
    expect(denialsFromSteps([block(1, "failed")], [step(1, { name: "bash" })])).toEqual([]);
  });

  it("names the current activity from the last step and keeps unknown spend unknown", () => {
    const live = workingActivity("executing", "Read src/retry.py", "2026-12-03T00:00:00Z", null);
    expect(live.activity).toBe("Read src/retry.py");
    expect(live.live).toBe(true);
    expect(live.spend).toBe("unknown");
    expect(workingActivity("done", "Tool call", null, 0.01).live).toBe(false);
  });

  it("counts down reconnect seconds and follows only at the bottom", () => {
    expect([countdownSeconds(0), countdownSeconds(1), countdownSeconds(1500)]).toEqual([0, 1, 2]);
    expect(nearBottom(900, 100, 1000)).toBe(true);
    expect(nearBottom(100, 100, 1000)).toBe(false);
  });
});
