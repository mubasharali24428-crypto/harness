// Batch 19 X3: one it.each case per key in MESSAGES (notifications).
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api";
import { notificationError } from "./notificationsApi";
const T: Record<string, string> = {"ILLEGAL_STATE": "A dismissed notification cannot be snoozed.", "INVALID_QUIET_HOURS": "Quiet hours need a start and an end that are different times.", "INVALID_TIMEZONE": "That time zone is not known. Pick one from the list.", "MUTE_CONFLICT": "That is already muted.", "NOT_FOUND": "That notification, scope or mute no longer exists, or you no longer have access to it.", "VALIDATION_ERROR": "Some of those values are not allowed. Check them and try again."};
const CODES = Object.keys(T);
describe("notifications codes3", () => {
  it.each(CODES)("%s", (code) => {
    const e = new ApiError("server message", code, 409);
    expect(notificationError(e), code).toBe(T[code]);
  });
  it("unknown code falls back", () => {
    expect(notificationError(new ApiError("server message", "UNKNOWN_X3", 409))).toBe("server message");
  });
});
