import { describe, expect, it } from "vitest";
import type { RunDto } from "../../app/runs/runsApi";
import {
  PANE_DEFAULT, PANE_MAX, PANE_MIN,
  clampPaneWidth, searchEmptyText, searchRuns, stepRowIndex, unreadRunIds,
} from "./shellNav";

const run = (id: string, status: string, goal: string): RunDto => ({
  id, projectId: "p1", status, goal, createdAt: "2026-01-01T00:00:00Z",
  startedAt: null, finishedAt: null,
});
const runs = [run("r1", "awaiting_plan_approval", "Fix the login bug"), run("r2", "executing", "Add tests")];

describe("E2 shell helpers", () => {
  it("searches loaded runs by goal, plain state and id", () => {
    expect(searchRuns(runs, "login").map((r) => r.id)).toEqual(["r1"]);
    expect(searchRuns(runs, "in progress").map((r) => r.id)).toEqual([]);
    expect(searchRuns(runs, "working").map((r) => r.id)).toEqual(["r2"]); // plain label
    expect(searchRuns(runs, "R2").map((r) => r.id)).toEqual(["r2"]);
    expect(searchRuns(runs, "  ")).toEqual(runs);
  });

  it("the empty state names the number of loaded runs searched", () => {
    expect(searchEmptyText(37)).toContain("Searched 37 loaded runs");
  });

  it("j/k stops at the ends and ignores other keys", () => {
    expect([stepRowIndex(0, "j", 2), stepRowIndex(1, "j", 2), stepRowIndex(0, "k", 2), stepRowIndex(-1, "j", 0)])
      .toEqual([1, 1, 0, -1]);
    expect(stepRowIndex(0, "x", 2)).toBe(0);
  });

  it("marks unread only when an event is newer than the viewer's visit", () => {
    const events = { r1: "2026-01-02T00:00:00Z", r2: "2026-01-01T00:00:00Z" };
    const viewed = { r1: "2026-01-01T12:00:00Z", r2: "2026-01-03T00:00:00Z" };
    expect(unreadRunIds(runs, events, viewed)).toEqual(["r1"]);
  });

  it("clamps the remembered pane width", () => {
    expect([clampPaneWidth(10), clampPaneWidth(9999), clampPaneWidth("abc"), clampPaneWidth(500)])
      .toEqual([PANE_MIN, PANE_MAX, PANE_DEFAULT, 500]);
  });
});
