// Batch 19 X3: one it.each case per key in FRIENDLY_ERROR_MESSAGES (libapi).
import { describe, expect, it } from "vitest";
import { ApiError } from "./api";
import { friendlyErrorMessage } from "@/lib/api";
const T: Record<string, string> = {"EXPIRED": "That code has expired. Request a fresh one to continue.", "INVALID_CODE": "That code isn't right. Double-check the email and try again.", "INVALID_STATE": "That action doesn't fit where things are right now. Refresh the page and check the run's current step.", "LOCKED": "Too many wrong attempts. Please wait a few minutes, then request a new code.", "NOT_FOUND": "We couldn't find what you asked for. It may have been deleted or is still being created.", "NO_BRIEF": "There's no brief to show yet. Generate one from the meeting before continuing.", "OWNERSHIP_REQUIRED": "We need to confirm this workspace belongs to you. Sign in with the email linked to the project.", "PLAN_MISMATCH": "The plan changed since you last looked. Reload it, then approve or request changes again.", "PLAN_NOT_APPROVED": "This work can't start until someone approves the plan. Ask your team to review it first.", "PLAN_NOT_FOUND": "No plan has been drawn up for this yet. Wait for one to be proposed, then review it.", "RATE_LIMITED": "You're doing that too quickly. Please wait a moment and try again.", "RATE_LIMIT_EXCEEDED": "You're doing that too quickly. Please wait a moment and try again.", "ROLE_DENIED": "Your role doesn't allow that action. Ask an admin on your team for help.", "SECURITY_POLICY_VIOLATION": "That action was blocked for safety reasons. If you think it's needed, ask your team admin."};
const CODES = Object.keys(T);
describe("libapi codes3", () => {
  it.each(CODES)("%s", (code) => {
    expect(friendlyErrorMessage(code)).toBe(T[code]);
  });
  it("unknown code falls back", () => {
    expect(friendlyErrorMessage("UNKNOWN_X3")).toBe(null);
  });
});
