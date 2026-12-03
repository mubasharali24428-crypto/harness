import { describe, expect, it } from "vitest";
import { typingParticipants } from "./presenceTyping";

describe("typingParticipants", () => {
  it("lists non-self users whose announcement mentions typing", () => {
    const names = typingParticipants([
      { userId: "ada", self: true, role: "admin", isLeader: true, presence: { status: "online" }, announcement: "" },
      { userId: "bo", self: false, role: "engineer", isLeader: false, presence: { status: "online" }, announcement: "typing direction…" },
    ]);
    expect(names).toEqual(["bo"]);
  });
});