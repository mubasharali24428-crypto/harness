// Batch 14 S3 draft: four uncovered states in the other multiplayer panels.
// Static-render / pure-model style, matching the existing vitest suites.
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api";
import { commentError } from "./discussionApi";
import { friendlyError } from "./controlApi";
import { searchReady } from "./discussionModel";

describe("uncovered states: other multiplayer families", () => {
  it("discussion maps PILOT_NOT_ENABLED to a plain-language notice", () => {
    const e = new ApiError("pilot is off", "PILOT_NOT_ENABLED", 404);
    expect(commentError(e)).toContain("not enabled for your team");
  });

  it("discussion rate limit becomes a plain-language cooldown", () => {
    const e = new ApiError("slow down", "RATE_LIMITED", 429);
    expect(commentError(e)).toMatch(/Wait 30 seconds/);
  });

  it("control maps LEASE_HELD to the documented sentence", () => {
    const e = new ApiError("raw", "LEASE_HELD", 409);
    expect(friendlyError(e)).toContain("Someone else holds control");
  });

  it("discussion search needs two characters", () => {
    expect(searchReady("a")).toBe(false);
    expect(searchReady("ab")).toBe(true);
  });
});
