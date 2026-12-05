// Batch 19 X3: one it.each case per key in MESSAGES (discussion).
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api";
import { commentError } from "./discussionApi";
const T: Record<string, string> = {"BAD_BODY": "Write something first. Comments are plain text, up to the length shown.", "BAD_CURSOR": "The list moved. Reload the comments.", "BAD_PARENT": "The comment you are replying to is not available.", "BAD_PATHS": "That file path is not valid.", "BAD_QUERY": "Type at least two characters to search.", "BAD_REF": "That reference is not available.", "BAD_RUN": "Name a run of this session to receive the guidance.", "COMMENT_DELETED": "This comment was deleted and cannot be restored.", "COMMENT_NOT_FOUND": "That comment no longer exists.", "COMMENT_UNAVAILABLE": "This comment was hidden, deleted or expired, so that is not possible.", "DISCUSSION_UNAVAILABLE": "Discussion is temporarily unavailable. Try again shortly.", "EDIT_WINDOW_CLOSED": "The time to edit this comment has passed.", "LEASE_HELD": "Someone else holds control, so your guidance was not sent directly.", "NOT_AUTHOR": "Only the person who wrote this comment can do that.", "NOT_FOUND": "This run or session is not available to you.", "NOT_PARTICIPANT": "Join the run before you send a comment as guidance.", "PARENT_UNAVAILABLE": "The comment you are replying to was hidden or removed.", "PILOT_NOT_ENABLED": "Discussion is not enabled for your team yet.", "REASON_REQUIRED": "Give a reason of at least three characters.", "REPLY_TOO_DEEP": "Replies can only nest a few levels. Reply to the thread above instead.", "ROLE_DENIED": "Your role cannot do that here.", "SCOPE_READ_ONLY": "This discussion is read-only now.", "SESSION_FULL": "This run is full."};
const CODES = Object.keys(T);
describe("discussion codes3", () => {
  it.each(CODES)("%s", (code) => {
    const e = new ApiError("server message", code, 409);
    expect(commentError(e), code).toBe(T[code]);
  });
  it("unknown code falls back", () => {
    expect(commentError(new ApiError("server message", "UNKNOWN_X3", 409))).toBe("server message");
  });
});
