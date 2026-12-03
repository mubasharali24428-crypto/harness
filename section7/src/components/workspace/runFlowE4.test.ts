import { describe, expect, it } from "vitest";
import {
  activeMention, applyMention, historyStep, parseDraft, pushHistory, rankMentions,
} from "./runFlow";

describe("E4 composer helpers", () => {
  it("finds the trailing @mention and replaces it with the chosen path", () => {
    expect(activeMention("look at @src/ret")).toEqual({ start: 8, partial: "src/ret" });
    expect(activeMention("look at @src/ret and more")).toBeNull();
    expect(applyMention("look at @src/ret", "src/retry.py")).toBe("look at @src/retry.py ");
  });

  it("ranks file suggestions by subsequence match and caps the list", () => {
    const paths = ["src/main.py", "src/retry.py", "tests/test_retry.py"];
    expect(rankMentions(paths, "retry")[0]).toBe("src/retry.py");
    expect(rankMentions(paths, "zzz")).toEqual([]);
    expect(rankMentions(paths, "").length).toBe(3);
    expect(rankMentions(paths, "", 2).length).toBe(2);
  });

  it("walks the input history up and down and stops at the ends", () => {
    const h = ["first", "second"];
    expect([historyStep(h, -1, "ArrowUp"), historyStep(h, 1, "ArrowUp"), historyStep(h, 0, "ArrowDown"), historyStep(h, -1, "ArrowDown")])
      .toEqual([0, 1, -1, -1]);
    expect(historyStep([], 0, "ArrowUp")).toBe(-1);
  });

  it("keeps the newest input first and drops duplicates", () => {
    expect(pushHistory(["a", "b"], "b")).toEqual(["b", "a"]);
    expect(pushHistory(["a"], "  ")).toEqual(["a"]);
  });

  it("parses the E4 commands and refuses them in the wrong state", () => {
    expect(parseDraft("/help", "executing")).toEqual({ kind: "command", name: "help" });
    expect(parseDraft("/model", "executing")).toEqual({ kind: "command", name: "model" });
    expect(parseDraft("/model", null)).toMatchObject({ kind: "error" }); // no run yet
    expect(parseDraft("/checkpoint", "done")).toMatchObject({ kind: "error" });
    expect(parseDraft("/retry", "executing")).toMatchObject({ kind: "error" });
  });
});
