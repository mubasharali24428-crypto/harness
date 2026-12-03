"use client";

// R3 composer, extended in E4: the one input on a run. With no run it takes a
// goal and proposes a plan; on a live run it sends direction, runs a slash
// command, or mentions a file with @. The draft is kept per run in this
// browser, ↑ in an empty composer walks the input history, ⌘Enter sends and
// Esc blurs. Every action is an existing API call.

import * as React from "react";
import { useRouter } from "next/navigation";
import { resumeWithChanges, stopAgent } from "@/lib/api";
import { getProjectId, setProjectId, setRunId } from "@/lib/auth";
import { loadErrorMessage } from "@/lib/humanize";
import { ModelPrefsForm } from "@/components/ModelPrefs";
import { stopNotice } from "@/components/Controls";
import { Button } from "@/components/ui";
import { proposePlan } from "../../../app/dashboard/planGateApi";
import { pauseOrResumeRun } from "../../../app/runs/runsApi";
import { getHistory, joinRun, sendRedirect } from "../../../app/projects/[projectId]/runs/[runId]/collabApi";
import { takesEffectText } from "../../../app/projects/[projectId]/runs/[runId]/collabModel";
import { listTree } from "../../../app/projects/[projectId]/tree/treeApi";
import {
  COMMANDS, activeMention, applyMention, composerMode, historyStep, parseDraft, pushHistory, rankMentions,
} from "./runFlow";

export const COMPOSER_INPUT_ID = "ws-composer-input";

interface SentDirection {
  id: string;
  text: string;
  status: string;
  seq: number | null;
  delivered?: boolean;
}

const PLACEHOLDER = {
  goal: "Describe what the agent should do. Enter proposes a plan; nothing runs before you approve it.",
  direction: "Send direction to the agent, or type / for commands and @ for a file.",
  plan: "",
  finished: "",
} as const;

const DISABLED_REASON = {
  plan: "Approve or edit the plan above first. Direction opens once the run starts.",
  finished: "This run has ended, so the agent no longer reads direction. Start a new run to continue.",
} as const;

const DRAFT_KEY = (runId: string | null) => "harness.composerDraft." + (runId ?? "new");
const HISTORY_KEY = "harness.composerHistory";
const MAX_HEIGHT = 240;

function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    return raw === null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback;
  }
}

function writeJson(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Private mode: the in-memory draft still works for this visit.
  }
}

export function Composer({
  runId, projectId, token, role, state, onChanged,
}: {
  runId: string | null;
  projectId: string | null;
  token: string;
  role?: string | null;
  state: string | null;
  onChanged?: () => void;
}) {
  const router = useRouter();
  const [draft, setDraft] = React.useState("");
  const [busy, setBusy] = React.useState(false);
  const [note, setNote] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [sent, setSent] = React.useState<SentDirection[]>([]);
  const [modelOpen, setModelOpen] = React.useState(false);
  const [history, setHistory] = React.useState<string[]>(() => readJson<string[]>(HISTORY_KEY, []));
  const [historyIndex, setHistoryIndex] = React.useState(-1);
  const [menuIndex, setMenuIndex] = React.useState(0);
  const [paths, setPaths] = React.useState<string[]>([]);
  const inputRef = React.useRef<HTMLTextAreaElement | null>(null);

  const mode = composerMode(state);
  const disabledReason = mode === "plan" || mode === "finished" ? DISABLED_REASON[mode] : null;
  const action = parseDraft(draft, state);

  // E4: the slash menu is the commands whose name starts with what was typed.
  const slash = draft.trimStart().startsWith("/") ? draft.trimStart().slice(1).split(/s+/, 1)[0].toLowerCase() : null;
  const menu = slash === null ? [] : COMMANDS.filter((c) => c.name.startsWith(slash));
  const mention = mode === "direction" ? activeMention(draft) : null;
  const mentionHits = mention ? rankMentions(paths, mention.partial) : [];

  // Restore this run's draft; a new run starts empty.
  React.useEffect(() => {
    setDraft(readJson<string>(DRAFT_KEY(runId), ""));
    setHistoryIndex(-1);
    setMenuIndex(0);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [runId]);
  React.useEffect(() => writeJson(DRAFT_KEY(runId), draft), [draft, runId]);
  React.useEffect(() => writeJson(HISTORY_KEY, history), [history]);

  // Auto-grow to fit the text, capped so the page never jumps far.
  React.useEffect(() => {
    const el = inputRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = Math.min(MAX_HEIGHT, el.scrollHeight) + "px";
  }, [draft]);

  // E4: file suggestions come from the project tree route, loaded on demand.
  React.useEffect(() => {
    if (!mention || !projectId) return;
    let alive = true;
    listTree(projectId, "", token)
      .then((listing) => {
        if (!alive) return;
        setPaths(listing.entries.filter((e) => e.type === "file").map((e) => e.name));
      })
      .catch(() => alive && setPaths([]));
    return () => {
      alive = false;
    };
  }, [mention?.partial, projectId, token]); // eslint-disable-line react-hooks/exhaustive-deps

  async function submit() {
    if (busy || disabledReason || action.kind === "empty") return;
    if (action.kind === "error") {
      setError(action.message);
      return;
    }
    setBusy(true);
    setError(null);
    setNote(null);
    try {
      if (action.kind === "command" && runId) {
        if (action.name === "stop") {
          setNote(stopNotice((await stopAgent(runId, token)).status));
        } else if (action.name === "pause" || action.name === "resume") {
          const r = await pauseOrResumeRun(runId, token, action.name);
          setNote(action.name === "resume"
            ? "Resumed: the agent continues from where it stopped."
            : r.status === "paused"
              ? "Paused: the agent cannot change files until you resume."
              : "Pausing: the agent may still finish the step it is on.");
        } else if (action.name === "retry") {
          const change = draft.trim().slice("/retry".length).trim();
          if (!change) {
            setError("Describe what should change: /retry <what to change>");
            return;
          }
          await resumeWithChanges(runId, change, token);
          setNote("Resumed with your change: the agent will apply it before continuing.");
        } else if (action.name === "checkpoint") {
          // Honest gap: the engine records checkpoints per edit batch; no manual create exists.
          setNote("Checkpoints are recorded by the engine after each edit batch; there is no manual checkpoint command yet.");
        } else if (action.name === "model" || action.name === "effort") {
          setModelOpen(true);
          setNote(action.name === "model" ? "Choose the run model below." : "Choose the reasoning effort below.");
        } else if (action.name === "help") {
          setNote("Commands: " + COMMANDS.map((c) => "/" + c.name).join(", "));
        }
      } else if (action.kind === "text" && !runId) {
        const proposed = await proposePlan(action.text, token, projectId ?? getProjectId());
        if (proposed.projectId) setProjectId(proposed.projectId);
        setRunId(proposed.runId);
        router.push("/projects/" + encodeURIComponent(proposed.projectId ?? "none") + "/runs/" + encodeURIComponent(proposed.runId));
        return; // keep the composer busy while the run page loads
      } else if (action.kind === "text" && runId) {
        await joinRun(runId, token).catch(() => {}); // steering needs a seat; already seated is fine
        const r = await sendRedirect(runId, token, { kind: "guidance", content: action.text, requestId: crypto.randomUUID() });
        const status = r.queued
          ? "Queued: the person in control must accept it before the agent sees it."
          : takesEffectText(r.takesEffect) ?? "Sent to the agent.";
        setSent((prev) => [...prev, { id: r.instructionId ?? String(r.seq ?? prev.length), text: action.text, status, seq: r.queued ? null : r.seq }]);
      }
      setHistory((prev) => pushHistory(prev, draft));
      setDraft("");
      setHistoryIndex(-1);
      onChanged?.();
    } catch (e) {
      setError(loadErrorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const waiting = sent.some((s) => s.seq !== null && !s.delivered);
  React.useEffect(() => {
    if (!waiting || !runId || !token) return;
    const timer = window.setInterval(() => {
      getHistory(runId, token, Number.MAX_SAFE_INTEGER)
        .then((page) => {
          const upTo = page.deliveredUpTo ?? 0;
          setSent((prev) => prev.map((s) => (s.seq !== null && s.seq <= upTo ? { ...s, delivered: true } : s)));
        })
        .catch(() => {});
    }, 5000);
    return () => window.clearInterval(timer);
  }, [waiting, runId, token]);

  const pick = (value: string) => {
    setDraft(value);
    setMenuIndex(0);
    requestAnimationFrame(() => inputRef.current?.focus());
  };

  return (
    <div className="ws-composer" data-testid="composer">
      {sent.length > 0 && (
        <ul className="ws-sent" aria-label="Direction you sent">
          {sent.map((s) => (
            <li key={s.id}>
              <span className="ws-sent-text">{s.text}</span>
              <span className="ws-sent-status">{s.delivered ? "Delivered to the agent." : s.status}</span>
            </li>
          ))}
        </ul>
      )}
      <textarea
        ref={inputRef}
        id={COMPOSER_INPUT_ID}
        className="ws-composer-input"
        rows={2}
        value={draft}
        disabled={busy || disabledReason !== null}
        aria-label={mode === "goal" ? "Goal for a new run" : "Direction for the agent"}
        aria-describedby="ws-composer-help"
        placeholder={disabledReason ?? PLACEHOLDER[mode]}
        onChange={(e) => {
          setDraft(e.target.value);
          setError(null);
          setMenuIndex(0);
        }}
        onKeyDown={(e) => {
          // E4: ↑/↓ pick from the open menu or walk the input history; Enter picks or sends.
          if (menu.length > 0 && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
            e.preventDefault();
            setMenuIndex((i) => Math.max(0, Math.min(menu.length - 1, i + (e.key === "ArrowDown" ? 1 : -1))));
            return;
          }
          if (mentionHits.length > 0 && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
            e.preventDefault();
            setMenuIndex((i) => Math.max(0, Math.min(mentionHits.length - 1, i + (e.key === "ArrowDown" ? 1 : -1))));
            return;
          }
          if (e.key === "Enter" && !e.nativeEvent.isComposing) {
            if (menu.length === 1 && draft.trim() === "/" + menu[0].name) {
              e.preventDefault();
              void submit();
              return;
            }
            if (menu.length === 1 || menu.length > 1) {
              e.preventDefault();
              pick("/" + menu[menuIndex].name + " ");
              return;
            }
            if (mentionHits.length > 0) {
              e.preventDefault();
              setDraft(applyMention(draft, mentionHits[menuIndex] ?? mentionHits[0]));
              return;
            }
            e.preventDefault();
            void submit();
            return;
          }
          if (e.key === "Escape") {
            e.preventDefault();
            inputRef.current?.blur();
            return;
          }
          if (e.key === "ArrowUp" && draft === "" && history.length > 0) {
            e.preventDefault();
            const next = historyStep(history, historyIndex, "ArrowUp");
            setHistoryIndex(next);
            setDraft(history[next] ?? "");
          } else if (e.key === "ArrowDown" && historyIndex >= 0) {
            e.preventDefault();
            const next = historyStep(history, historyIndex, "ArrowDown");
            setHistoryIndex(next);
            setDraft(next < 0 ? "" : history[next] ?? "");
          }
        }}
      />
      {menu.length > 0 && mode === "direction" && (
        <ul className="ws-commands" aria-label="Commands" data-testid="slash-menu">
          {menu.map((c, i) => (
            <li key={c.name} className={(i === menuIndex ? "sel " : "") + (state !== null && c.ok(state) ? "" : "off")}
              data-command={c.name}>
              <code>/{c.name}</code> {c.hint}
              {state !== null && !c.ok(state) ? " (" + c.why + ")" : ""}
            </li>
          ))}
        </ul>
      )}
      {mentionHits.length > 0 && (
        <ul className="ws-commands" aria-label="Files" data-testid="mention-menu">
          {mentionHits.map((path, i) => (
            <li key={path} className={i === menuIndex ? "sel" : ""} data-path={path}>@{path}</li>
          ))}
        </ul>
      )}
      <div className="ws-composer-foot">
        <details className="ws-composer-model" onToggle={(e) => e.currentTarget.open && setModelOpen(true)}>
          <summary>Model and effort</summary>
          {modelOpen && <ModelPrefsForm token={token} role={role} variant="compact" />}
        </details>
        <span id="ws-composer-help" className="ws-composer-help">
          {disabledReason ?? "Enter to send · Shift+Enter for a new line · / for commands · @ for a file"}
        </span>
        <Button variant="primary" size="sm" disabled={busy || disabledReason !== null || action.kind === "empty"}
          onClick={() => void submit()} testId="composer-send">
          {busy ? "Sending…" : mode === "goal" ? "Propose plan" : "Send"}
        </Button>
      </div>
      {note && <p role="status" className="ws-composer-note">{note}</p>}
      {error && <p role="alert" className="ws-composer-error">{error}</p>}
    </div>
  );
}
