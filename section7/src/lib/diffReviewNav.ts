// Pure keyboard and selection rules for the run diff pane (E5).

import type { DiffFile, DiffLine } from "@/components/workspace/diffParse";

/** Default visible body lines before the large-file guard offers more. */
export const DIFF_VISIBLE_LINE_CAP = 240;

export function clampFileIndex(index: number, fileCount: number): number {
  if (fileCount <= 0) return 0;
  return Math.max(0, Math.min(fileCount - 1, index));
}

/** j/k moves the active file; stops at the ends. */
export function moveFileIndex(current: number, delta: number, fileCount: number): number {
  if (fileCount <= 0) return 0;
  const next = current + delta;
  if (next < 0) return 0;
  if (next >= fileCount) return fileCount - 1;
  return next;
}

/** Indices of hunk headers (@@ lines) inside one parsed file. */
export function hunkHeaderIndices(lines: DiffLine[]): number[] {
  const out: number[] = [];
  lines.forEach((line, i) => {
    if (line.tone === "meta" && line.text.startsWith("@@")) out.push(i);
  });
  return out;
}

export function moveHunkIndex(current: number, delta: number, hunks: number[]): number {
  if (hunks.length === 0) return 0;
  const pos = hunks.indexOf(current);
  const at = pos >= 0 ? pos : 0;
  const next = at + delta;
  if (next < 0) return hunks[0];
  if (next >= hunks.length) return hunks[hunks.length - 1];
  return hunks[next];
}

export function toggleReviewedPath(reviewed: ReadonlySet<string>, path: string): Set<string> {
  const next = new Set(reviewed);
  if (next.has(path)) next.delete(path);
  else next.add(path);
  return next;
}

/** Rebuild unified diff text for one file for CodeMirror (preserves prefixes). */
export function fileDiffDoc(file: DiffFile, lines: DiffLine[]): string {
  return lines
    .map((line) => {
      if (line.tone === "add") return `+${line.text}`;
      if (line.tone === "del") return `-${line.text}`;
      if (line.tone === "meta") return line.text;
      return line.text ? ` ${line.text}` : " ";
    })
    .join("\n");
}

export function sliceVisibleLines(lines: DiffLine[], cap: number, expanded: boolean): {
  lines: DiffLine[];
  hidden: number;
} {
  if (expanded || lines.length <= cap) return { lines, hidden: 0 };
  return { lines: lines.slice(0, cap), hidden: lines.length - cap };
}

export type DiffViewMode = "unified" | "split";

/** Split one file's lines into a before column (del + context) and after column (add + context). */
const splitPad = (): DiffLine => ({ tone: "context", text: "", oldNo: null, newNo: null });

/** Side-by-side columns; adjacent del+add share one row. */
export function splitFileSides(lines: DiffLine[]): { before: DiffLine[]; after: DiffLine[] } {
  const before: DiffLine[] = [];
  const after: DiffLine[] = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.tone === "meta") {
      before.push(line);
      after.push(line);
    } else if (line.tone === "del") {
      const next = lines[i + 1];
      if (next?.tone === "add") {
        before.push(line);
        after.push(next);
        i++;
      } else {
        before.push(line);
        after.push(splitPad());
      }
    } else if (line.tone === "add") {
      before.push(splitPad());
      after.push(line);
    } else {
      before.push(line);
      after.push(line);
    }
  }
  return { before, after };
}

/** Map a hunk's source-line index into the unified doc's 0-based line number. */
export function hunkDocLineIndex(visibleLines: DiffLine[], hunkSourceIndex: number): number {
  const idx = visibleLines.findIndex((_, i) => i === hunkSourceIndex);
  return idx >= 0 ? idx : 0;
}