"use client";

// DiffPane — file tree, unified/split view, j/k n/p r, CodeMirror, hunk comments.

import * as React from "react";
import type { EditorView } from "@codemirror/view";
import type { RunView } from "./useRun";
import { fileStatLabel, parseUnifiedDiff, type DiffLine } from "./diffParse";
import { EmptyState, ErrorState, LoadingState } from "@/components/States";
import { Button } from "@/components/ui";
import { scrollDiffLine, useEditorView, diffHighlight } from "@/lib/codemirror";
import {
  DIFF_VISIBLE_LINE_CAP,
  fileDiffDoc,
  hunkDocLineIndex,
  hunkHeaderIndices,
  moveFileIndex,
  moveHunkIndex,
  sliceVisibleLines,
  splitFileSides,
  toggleReviewedPath,
  type DiffViewMode,
} from "@/lib/diffReviewNav";
import type { DiffComment } from "./reviewFlow";
import { commentAsDirection } from "./reviewFlow";

function LineNo({ n }: { n: number | null }) {
  return <span className="ws-diff-no">{n === null ? "" : n}</span>;
}

function DiffLineRow({ line }: { line: DiffLine }) {
  if (!line.text && line.tone === "context" && line.oldNo === null) {
    return <div className="ws-diff-line context empty" aria-hidden="true"><code> </code></div>;
  }
  const numbered = line.tone !== "meta";
  return (
    <div className={`ws-diff-line ${line.tone}`} data-hunk-line={line.tone === "meta" ? "true" : undefined}>
      <LineNo n={numbered ? line.oldNo : null} />
      <LineNo n={numbered ? line.newNo : null} />
      <code>{line.text || " "}</code>
    </div>
  );
}

function CommentForm({
  path,
  line,
  hunkLabel,
  onComment,
}: {
  path: string;
  line: number | null;
  hunkLabel?: string | null;
  onComment: (c: DiffComment) => Promise<void>;
}) {
  const [lineNo, setLineNo] = React.useState(line !== null ? String(line) : "");
  const [body, setBody] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const parsedLine = lineNo ? Number(lineNo) : line;
  const preview = body.trim()
    ? `Direction preview: ${commentAsDirection({ path, line: parsedLine, body: body.trim() })}`
    : null;
  return (
    <details className="ws-diff-comment" open={Boolean(hunkLabel)}>
      <summary>{hunkLabel ? `Comment on hunk ${hunkLabel}` : "Comment on this file"}</summary>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!body.trim() || busy) return;
          setBusy(true);
          void onComment({ path, line: parsedLine, body: body.trim() })
            .then(() => {
              setBody("");
              if (!line) setLineNo("");
            })
            .catch(() => {})
            .finally(() => setBusy(false));
        }}
      >
        <label>
          Line (optional)
          <input type="number" min={1} value={lineNo} onChange={(e) => setLineNo(e.target.value)} />
        </label>
        <label>
          Comment
          <textarea rows={2} required value={body} onChange={(e) => setBody(e.target.value)} />
        </label>
        {preview ? <p className="ws-diff-note" role="status">{preview}</p> : null}
        <Button type="submit" size="sm" disabled={busy || !body.trim()}>{busy ? "Sending…" : "Add comment"}</Button>
      </form>
    </details>
  );
}

function DiffSplitView({ before, after }: { before: DiffLine[]; after: DiffLine[] }) {
  return (
    <div className="ws-diff-split" data-testid="diff-split-view">
      <div className="ws-diff-split-col" aria-label="Before">
        <p className="ws-diff-note">Before</p>
        {before.map((line, j) => (
          <DiffLineRow key={`b-${j}`} line={line} />
        ))}
      </div>
      <div className="ws-diff-split-col" aria-label="After">
        <p className="ws-diff-note">After</p>
        {after.map((line, j) => (
          <DiffLineRow key={`a-${j}`} line={line} />
        ))}
      </div>
    </div>
  );
}

function DiffCodeMirror({
  filePath,
  doc,
  compact,
  showWhitespace,
  scrollToSourceLine,
}: {
  filePath: string;
  doc: string;
  compact: boolean;
  showWhitespace: boolean;
  scrollToSourceLine: number | null;
}) {
  const viewRef = React.useRef<EditorView | null>(null);
  const containerRef = useEditorView(doc, {
    readOnly: true,
    label: `Diff of ${filePath}`,
    extensions: [diffHighlight],
    onView: (v) => {
      viewRef.current = v;
    },
  });

  React.useEffect(() => {
    const view = viewRef.current;
    if (!view || scrollToSourceLine === null) return;
    scrollDiffLine(view, scrollToSourceLine);
  }, [scrollToSourceLine, doc]);

  if (compact) {
    return (
      <pre className={`ws-diff-code compact${showWhitespace ? " ws-diff-ws" : ""}`} tabIndex={0}
        aria-label={`Diff of ${filePath}`}>
        {doc}
      </pre>
    );
  }
  return (
    <div
      ref={containerRef}
      className={`ws-diff-cm${showWhitespace ? " ws-diff-ws" : ""}`}
      data-testid="diff-codemirror"
      style={{ minHeight: 120, maxHeight: 480, border: "1px solid var(--border-soft)", borderRadius: "var(--radius-sm)", overflow: "hidden" }}
    />
  );
}

export function DiffPane({ view, compact = false, onComment }: {
  view: RunView;
  compact?: boolean;
  onComment?: (c: DiffComment) => Promise<void>;
}) {
  const { review, reviewState, agg, error, retry } = view;
  const [reviewed, setReviewed] = React.useState<ReadonlySet<string>>(new Set());
  const [fileIndex, setFileIndex] = React.useState(0);
  const [activeHunkLine, setActiveHunkLine] = React.useState(0);
  const [expandedLines, setExpandedLines] = React.useState(false);
  const [showWhitespace, setShowWhitespace] = React.useState(false);
  const [viewMode, setViewMode] = React.useState<DiffViewMode>("unified");
  const paneRef = React.useRef<HTMLDivElement | null>(null);

  const prId = agg?.prId ?? null;
  const diffText = review?.diff ?? "";
  const parsed = React.useMemo(() => (review && prId ? parseUnifiedDiff(diffText) : []), [review, prId, diffText]);
  const changed = review?.changed_files ?? review?.changedFiles ?? [];
  const stats = React.useMemo(
    () => changed.map((f) => ({
      path: f.path,
      additions: f.additions,
      deletions: f.deletions,
      status: (f as { status?: string }).status ?? "changed",
    })),
    [changed],
  );
  const statByPath = React.useMemo(() => new Map(stats.map((f) => [f.path, fileStatLabel(f)])), [stats]);

  const safeIndex = parsed.length === 0 ? 0 : Math.min(fileIndex, parsed.length - 1);
  const active = parsed[safeIndex] ?? null;
  const hunkIndices = active ? hunkHeaderIndices(active.lines) : [];
  const { lines: visibleLines, hidden } = active
    ? sliceVisibleLines(active.lines, DIFF_VISIBLE_LINE_CAP, expandedLines)
    : { lines: [], hidden: 0 };
  const activeDoc = active ? fileDiffDoc(active, visibleLines) : "";
  const splitSides = active ? splitFileSides(visibleLines) : { before: [], after: [] };
  const activeHunk = active?.lines[activeHunkLine];
  const hunkLabel = activeHunk?.tone === "meta" ? activeHunk.text : null;
  const scrollLine = active ? hunkDocLineIndex(visibleLines, activeHunkLine) : null;

  React.useEffect(() => {
    setFileIndex(0);
    setActiveHunkLine(0);
    setExpandedLines(false);
  }, [diffText, prId]);

  React.useEffect(() => {
    if (hunkIndices.length > 0) setActiveHunkLine(hunkIndices[0]);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [safeIndex, active?.path]);

  React.useEffect(() => {
    if (active && activeHunkLine >= DIFF_VISIBLE_LINE_CAP && !expandedLines) {
      setExpandedLines(true);
    }
  }, [activeHunkLine, active, expandedLines]);

  const onKeyDown = React.useCallback((e: React.KeyboardEvent) => {
    if (!active || parsed.length === 0) return;
    const tag = (e.target as HTMLElement).tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || (e.target as HTMLElement).isContentEditable) return;

    if (e.key === "j" || e.key === "k") {
      e.preventDefault();
      setFileIndex((i) => moveFileIndex(i, e.key === "j" ? 1 : -1, parsed.length));
      return;
    }
    if (e.key === "r") {
      e.preventDefault();
      setReviewed((prev) => toggleReviewedPath(prev, active.path));
      return;
    }
    if ((e.key === "n" || e.key === "p") && hunkIndices.length > 0) {
      e.preventDefault();
      const delta = e.key === "n" ? 1 : -1;
      setActiveHunkLine((line) => moveHunkIndex(line, delta, hunkIndices));
    }
  }, [active, hunkIndices, parsed.length]);

  if (!agg) return null;
  if (reviewState === "loading") return <LoadingState label="Loading the diff…" rows={3} />;
  if (reviewState === "error") {
    return <ErrorState title="The diff didn't load" message={error ?? "The review service could not be reached."} onRetry={retry} />;
  }
  if (!review || !prId) {
    return (
      <EmptyState
        title="No pull request yet"
        body="The diff appears here the moment the agent opens a pull request for this run."
      />
    );
  }
  if (changed.length === 0 && parsed.length === 0) {
    return (
      <EmptyState
        title="No textual changes recorded"
        body="The pull request exists but the review service recorded no textual diff for it."
      />
    );
  }

  return (
    <div
      className="ws-diff"
      data-testid="preview-diff"
      ref={paneRef}
      tabIndex={0}
      role="region"
      aria-label="Pull request diff"
      onKeyDown={onKeyDown}
    >
      <p className="ws-diff-note" role="status" data-testid="diff-reviewed-count">
        {parsed.filter((f) => reviewed.has(f.path)).length} of {parsed.length} files marked reviewed · j/k file · n/p hunk · r reviewed
      </p>
      <div className="ws-diff-toolbar">
        <div className="ws-diff-view-toggle" role="group" aria-label="Diff layout">
          <button type="button" className={viewMode === "unified" ? "active" : ""} aria-pressed={viewMode === "unified"}
            onClick={() => setViewMode("unified")}>Unified</button>
          <button type="button" className={viewMode === "split" ? "active" : ""} aria-pressed={viewMode === "split"}
            onClick={() => setViewMode("split")}>Split</button>
        </div>
        <label className="ws-diff-reviewed">
          <input type="checkbox" checked={showWhitespace} onChange={(e) => setShowWhitespace(e.target.checked)} />
          Show whitespace
        </label>
      </div>
      <div className="ws-diff-layout">
        <ul className="ws-diff-files" aria-label="Changed files">
          {parsed.map((file, i) => {
            const stat = statByPath.get(file.path);
            const tick = reviewed.has(file.path) ? " ✓" : "";
            return (
              <li key={file.path}>
                <button
                  type="button"
                  className={`ws-diff-file-btn${i === safeIndex ? " active" : ""}`}
                  aria-current={i === safeIndex ? "true" : undefined}
                  onClick={() => setFileIndex(i)}
                >
                  <code>{file.path}</code>
                  {stat ? <span className="ws-diff-stat">{stat}{tick}</span> : <span className="ws-diff-stat">{tick}</span>}
                </button>
              </li>
            );
          })}
        </ul>
        {active && !reviewed.has(active.path) ? (
          <section className="ws-diff-file" aria-label={`Diff of ${active.path}`}>
            <h3 className="ws-diff-path">
              <code>{active.path}</code>
              {statByPath.get(active.path) ? <span className="ws-diff-stat">{statByPath.get(active.path)}</span> : null}
            </h3>
            {hunkLabel ? (
              <p className="ws-diff-note" role="status" data-testid="active-hunk">
                Focused hunk: <code>{hunkLabel}</code>
              </p>
            ) : null}
            <label className="ws-diff-reviewed">
              <input
                type="checkbox"
                checked={reviewed.has(active.path)}
                onChange={() => setReviewed((prev) => toggleReviewedPath(prev, active.path))}
              />
              Mark reviewed (r)
            </label>
            {viewMode === "split" ? (
              <DiffSplitView before={splitSides.before} after={splitSides.after} />
            ) : (
              <DiffCodeMirror
                filePath={active.path}
                doc={activeDoc}
                compact={compact}
                showWhitespace={showWhitespace}
                scrollToSourceLine={scrollLine}
              />
            )}
            {hidden > 0 ? (
              <Button type="button" size="sm" variant="secondary" onClick={() => setExpandedLines(true)}>
                Show {hidden.toLocaleString()} more lines
              </Button>
            ) : null}
            {onComment ? (
              <CommentForm
                path={active.path}
                line={activeHunk?.newNo ?? activeHunk?.oldNo ?? null}
                hunkLabel={hunkLabel}
                onComment={onComment}
              />
            ) : null}
          </section>
        ) : active && reviewed.has(active.path) ? (
          <p className="ws-diff-note" role="status">
            <code>{active.path}</code> marked reviewed. Press r or pick it in the file list to show it again.
          </p>
        ) : null}
      </div>
      <p className="ws-diff-note">This is the pull request's full diff.</p>
    </div>
  );
}