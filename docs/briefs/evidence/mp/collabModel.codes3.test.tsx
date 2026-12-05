// Batch 19 X3: one it.each case per key in PLAIN_ERRORS (collabModel).
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api";
import { plainError } from "./collabModel";
const T: Record<string, string> = {"BAD_ACTION": "That kind of change is not supported.", "BAD_CONTENT": "Write the direction first. It cannot be empty or very long.", "BAD_KIND": "That kind of direction is not supported.", "BAD_PATHS": "One of the file paths is not allowed. Use paths inside the project.", "BAD_PROPOSAL": "Describe the change in a few words. The description or the diff is empty or too large.", "BAD_REASON": "The reason is too long. Shorten it.", "BAD_RECIPIENT": "Pick a teammate who has joined this run as an engineer or admin.", "DIGEST_MISMATCH": "The proposal changed after you looked at it. Review it again before deciding.", "EXPIRED": "This request ran out of time. Ask for it again.", "HANDOFF_DECIDED": "Someone else already answered this handoff.", "HANDOFF_PENDING": "A handoff is already waiting for an answer.", "LEADER_CHANGED": "The leader changed while you were doing that. Check who leads now and try again.", "LEADER_EXISTS": "This run already has a leader. Ask them to hand it over.", "NOT_AMENDABLE": "This request can no longer be edited.", "NOT_APPROVED": "This change is not approved, or it was edited after it was approved. It needs a new decision.", "NOT_EXECUTING": "This change is not being applied right now.", "NOT_FOUND": "That run or request is not available to you.", "NOT_LEADER": "Only the person leading this run can do that.", "NOT_PARTICIPANT": "Join this run first, then try again.", "NOT_PENDING": "This request was already decided.", "NOT_REQUESTER": "Only the person who asked for this change can edit it.", "REASON_REQUIRED": "Say why. Changes to scope or permissions need a reason.", "ROLE_DENIED": "Your role on this team can read this run but not change it.", "SELF_APPROVAL": "Another leader has to approve your own request.", "SELF_HANDOFF": "You already lead this run. Pick a teammate to hand it to.", "SESSION_FULL": "This run has reached its limit of people. Ask the leader to make room."};
const CODES = Object.keys(T);
describe("collabModel codes3", () => {
  it.each(CODES)("%s", (code) => {
    const e = new ApiError("server message", code, 409);
    expect(plainError(e), code).toBe(T[code]);
  });
  it("unknown code falls back", () => {
    expect(plainError(new ApiError("server message", "UNKNOWN_X3", 409))).toBe(null);
  });
});
