// Batch 19 X3: one it.each case per key in MESSAGES (controlApi).
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api";
import { friendlyError } from "./controlApi";
const T: Record<string, string> = {"AGENT_BUDGET_EXHAUSTED": "That agent has used up its budget, so it cannot resume.", "ALREADY_RESOLVED": "That conflict was already resolved.", "BAD_RECIPIENT": "The new owner must be an active member of the session.", "ILLEGAL_TRANSITION": "That agent has already finished or cannot change state.", "INTENT_CONFLICT": "That change clashes with a newer one. Review the conflict and choose which to keep.", "LEADER_MUST_HAND_OFF": "You lead this run. Hand the lead to a teammate first.", "LEASE_HELD": "Someone else holds control right now. Request it instead.", "NOT_LEADER": "Only the person who holds control can do that.", "NOT_PARTICIPANT": "Join the run first.", "NOT_PENDING": "That was already decided or has expired.", "PRESENCE_DISABLED": "Your team has turned presence off.", "QUEUE_FULL": "Too many suggestions are waiting for the leader. Try again after they have reviewed some.", "QUEUE_ORDER": "Someone asked for control before you. They get the first chance.", "ROLE_DENIED": "Your role can only observe this run.", "SELF_TRANSFER": "The session already belongs to that person.", "SESSION_FULL": "This run is full. Ask someone to leave, or try again later.", "STALE_CLIENT_STATE": "The owner changed while you were looking. The page now shows the current owner.", "STALE_INTENT_VERSION": "The run's plan changed while you were looking. Reload and try again.", "TOO_MANY_DEVICES": "You are online on too many devices for this run."};
const CODES = Object.keys(T);
describe("controlApi codes3", () => {
  it.each(CODES)("%s", (code) => {
    const e = new ApiError("server message", code, 409);
    expect(friendlyError(e), code).toBe(T[code]);
  });
  it("unknown code falls back", () => {
    expect(friendlyError(new ApiError("server message", "UNKNOWN_X3", 409))).toBe("server message");
  });
});
