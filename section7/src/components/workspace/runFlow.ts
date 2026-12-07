// R3 pure rules: what the composer does with a draft, and what the run asks of
// a person when it stops. No fetches, no DOM, so vitest covers them in node.

export type ComposerMode = "goal" | "plan" | "direction" | "finished";

const LIVE = new Set(["planning", "executing", "paused", "blocked", "awaiting_done_signal", "reviewing"]);

/** What the composer is for, given the run's state (null = no run yet). */
export function composerMode(state: string | null): ComposerMode {
  if (state === null) return "goal";
  if (state === "awaiting_plan_approval") return "plan";
  return LIVE.has(state) ? "direction" : "finished";
}

export const COMMANDS = [
  { name: "pause", hint: "Pause the agent", ok: (s: string) => s === "executing", why: "the run is not executing" },
  { name: "resume", hint: "Resume a paused run", ok: (s: string) => s === "paused" || s === "blocked", why: "the run is not paused" },
  { name: "stop", hint: "Stop the run", ok: (s: string) => LIVE.has(s), why: "the run is not active" },
  // E4: the rest of the menu. retry/checkpoint are honoured by the engine's own
  // controls; model/effort open the picker; help lists the menu.
  { name: "retry", hint: "Retry the run from its last checkpoint", ok: (s: string) => s === "failed" || s === "blocked", why: "only a failed or blocked run can be retried" },
  { name: "checkpoint", hint: "Record a checkpoint of the workspace", ok: (s: string) => LIVE.has(s), why: "the run is not active" },
  { name: "model", hint: "Change the model for this team", ok: () => true, why: "" },
  { name: "effort", hint: "Change the reasoning effort", ok: () => true, why: "" },
  { name: "help", hint: "Show the commands", ok: () => true, why: "" },
] as const;

export type CommandName = (typeof COMMANDS)[number]["name"];

export type ComposerAction =
  | { kind: "empty" }
  | { kind: "text"; text: string }
  | { kind: "command"; name: CommandName }
  | { kind: "error"; message: string };

/** The slash token being typed ("/sto" → "sto", "/STOP now" → "stop"), or null
 *  when the draft is not a command. Splits on whitespace, never on the letter s. */
export function activeSlash(draft: string): string | null {
  const text = draft.trimStart();
  return text.startsWith("/") ? text.slice(1).split(/\s+/, 1)[0].toLowerCase() : null;
}

/** A draft is a slash command only when it starts with "/"; anything else is text. */
export function parseDraft(draft: string, state: string | null): ComposerAction {
  const text = draft.trim();
  if (!text) return { kind: "empty" };
  if (!text.startsWith("/")) return { kind: "text", text };
  const name = text.slice(1).split(/\s+/, 1)[0].toLowerCase();
  const command = COMMANDS.find((c) => c.name === name);
  if (!command) {
    return { kind: "error", message: `Unknown command /${name}. Available: ${COMMANDS.map((c) => `/${c.name}`).join(", ")}.` };
  }
  if (state === null || !command.ok(state)) {
    return { kind: "error", message: `/${command.name} does nothing now: ${state === null ? "there is no run yet" : command.why}.` };
  }
  return { kind: "command", name: command.name };
}

/** E4: the trailing "@partial" the caret sits in, or null. A mention token
 *  starts at "@" and runs to whitespace, so "@src/ret" yields "src/ret". */
export function activeMention(draft: string, caret = draft.length): { start: number; partial: string } | null {
  const before = draft.slice(0, caret);
  const at = before.lastIndexOf("@");
  if (at < 0) return null;
  const partial = before.slice(at + 1);
  if (/\s/.test(partial)) return null;
  return { start: at, partial };
}

/** E4: replace the trailing mention with the chosen path. */
export function applyMention(draft: string, path: string, caret = draft.length): string {
  const hit = activeMention(draft, caret);
  if (!hit) return draft;
  return draft.slice(0, hit.start) + "@" + path + " " + draft.slice(caret);
}

/** E4: fuzzy subsequence match used to rank file suggestions. */
export function mentionScore(path: string, partial: string): number {
  const p = partial.toLowerCase();
  if (!p) return 0;
  const v = path.toLowerCase();
  let at = -1;
  for (const ch of p) {
    const hit = v.indexOf(ch, at + 1);
    if (hit < 0) return -1;
    at = hit;
  }
  return at + 1;
}

export function rankMentions(paths: string[], partial: string, cap = 8): string[] {
  if (!partial) return paths.slice(0, cap);
  return paths
    .map((path, index) => ({ path, index, score: mentionScore(path, partial) }))
    .filter((x) => x.score >= 0)
    .sort((a, b) => a.score - b.score || a.index - b.index)
    .slice(0, cap)
    .map((x) => x.path);
}

/** E4: per-viewer input history. ↑ in an empty composer walks back through it. */
export function historyStep(history: string[], index: number, key: "ArrowUp" | "ArrowDown"): number {
  if (history.length === 0) return -1;
  if (key === "ArrowUp") return Math.min(history.length - 1, index + 1);
  return Math.max(-1, index - 1);
}

export function pushHistory(history: string[], text: string, limit = 50): string[] {
  const trimmed = text.trim();
  if (!trimmed) return history;
  return [trimmed, ...history.filter((h) => h !== trimmed)].slice(0, limit);
}

export interface NextStep {
  recap: string;
  question: string;
  action: "diff" | "resume" | "direction" | "new";
  label: string;
}

/** The box shown when a run stops moving: a short recap, one question, one button. */
export function nextStep(state: string): NextStep | null {
  switch (state) {
    case "pr_opened":
      return { recap: "The agent finished its work and opened a pull request. Nothing merges without a person.",
        question: "Review the changes?", action: "diff", label: "Open the diff" };
    case "paused":
      return { recap: "The run is paused. The agent cannot change files until it is resumed.",
        question: "Resume the run?", action: "resume", label: "Resume" };
    case "blocked":
      return { recap: "The run is blocked. It will not continue until a person decides what happens next.",
        question: "Tell the agent how to continue?", action: "direction", label: "Write direction" };
    case "done":
    case "completed":
    case "stopped":
    case "cancelled":
    case "failed":
      return { recap: state === "failed" ? "The run failed. The steps above show how far it got."
          : state === "stopped" || state === "cancelled" ? "The run was stopped. The agent can no longer change files."
          : "The run has finished.",
        question: "Start another run?", action: "new", label: "New run" };
    default:
      return null;
  }
}

/** One item per non-empty line: how the plan editor's text areas map to lists. */
export function linesToList(text: string): string[] {
  return text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
}
