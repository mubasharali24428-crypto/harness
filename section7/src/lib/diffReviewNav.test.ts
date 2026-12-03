import { describe, expect, it } from "vitest";
import {
  DIFF_VISIBLE_LINE_CAP,
  fileDiffDoc,
  hunkHeaderIndices,
  moveFileIndex,
  moveHunkIndex,
  hunkDocLineIndex,
  sliceVisibleLines,
  splitFileSides,
  toggleReviewedPath,
} from "./diffReviewNav";
import type { DiffLine } from "@/components/workspace/diffParse";

describe("diffReviewNav", () => {
  it("moves file index with j/k and stops at ends", () => {
    expect(moveFileIndex(1, -1, 3)).toBe(0);
    expect(moveFileIndex(1, 1, 3)).toBe(2);
    expect(moveFileIndex(0, -1, 3)).toBe(0);
    expect(moveFileIndex(2, 1, 3)).toBe(2);
  });

  it("toggles reviewed paths", () => {
    expect([...toggleReviewedPath(new Set(["a.ts"]), "a.ts")]).toEqual([]);
    expect([...toggleReviewedPath(new Set(), "b.ts")]).toEqual(["b.ts"]);
  });

  it("finds hunk headers and moves n/p between them", () => {
    const lines: DiffLine[] = [
      { tone: "meta", text: "@@ -1,3 +1,3 @@", oldNo: null, newNo: null },
      { tone: "context", text: "a", oldNo: 1, newNo: 1 },
      { tone: "meta", text: "@@ -8,2 +8,2 @@", oldNo: null, newNo: null },
    ];
    const hunks = hunkHeaderIndices(lines);
    expect(hunks).toEqual([0, 2]);
    expect(moveHunkIndex(0, 1, hunks)).toBe(2);
    expect(moveHunkIndex(2, -1, hunks)).toBe(0);
    expect(moveHunkIndex(0, -1, hunks)).toBe(0);
  });

  it("caps visible diff lines with an honest hidden count", () => {
    const lines = Array.from({ length: DIFF_VISIBLE_LINE_CAP + 50 }, (_, i) => ({
      tone: "context" as const,
      text: `line ${i}`,
      oldNo: i,
      newNo: i,
    }));
    const sliced = sliceVisibleLines(lines, DIFF_VISIBLE_LINE_CAP, false);
    expect(sliced.lines.length).toBe(DIFF_VISIBLE_LINE_CAP);
    expect(sliced.hidden).toBe(50);
    expect(sliceVisibleLines(lines, DIFF_VISIBLE_LINE_CAP, true).hidden).toBe(0);
  });

  it("splits del and add lines into before/after columns", () => {
    const lines: DiffLine[] = [
      { tone: "meta", text: "@@", oldNo: null, newNo: null },
      { tone: "del", text: "a", oldNo: 1, newNo: null },
      { tone: "add", text: "b", oldNo: null, newNo: 1 },
    ];
    const { before, after } = splitFileSides(lines);
    expect(before.length).toBe(2);
    expect(before[1].tone).toBe("del");
    expect(after[1].tone).toBe("add");
    expect(after[1].text).toBe("b");
  });

  it("maps hunk source index to doc line index", () => {
    const lines: DiffLine[] = [
      { tone: "context", text: "a", oldNo: 1, newNo: 1 },
      { tone: "meta", text: "@@", oldNo: null, newNo: null },
    ];
    expect(hunkDocLineIndex(lines, 1)).toBe(1);
  });

  it("rebuilds a file doc with diff prefixes", () => {
    const doc = fileDiffDoc(
      { path: "a.ts", lines: [] },
      [
        { tone: "meta", text: "@@", oldNo: null, newNo: null },
        { tone: "add", text: "x", oldNo: null, newNo: 1 },
        { tone: "del", text: "y", oldNo: 1, newNo: null },
        { tone: "context", text: "z", oldNo: 2, newNo: 2 },
      ],
    );
    expect(doc).toBe("@@\n+x\n-y\n z");
  });
});