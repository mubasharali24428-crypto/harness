// Operability slice 5: what the command palette lists, as a pure function of the viewer's role,
// so the rules are tested without cmdk or a browser.
//
// - Routes use the same labels as the sidebar menu and the settings nav (one list, lib/commands).
// - An entry with a "g then <key>" shortcut carries it, so the palette shows it.
// - Role-gated actions appear only for a role that can do them. An unknown or missing role gets
//   no gated action (least privilege) but still gets every route: the server decides what a page
//   shows, the palette only gets a person there.
import { NAV_COMMANDS, OTHER_PAGES, SETTINGS_PAGES, shortcutText } from "./commands";

export type KnownRole = "admin" | "engineer" | "viewer" | "guest";

export interface PaletteEntry {
  id: string;
  label: string;
  /** Text cmdk filters on: label plus keywords. */
  value: string;
  href?: string;
  /** Keys of the "g then <key>" sequence, e.g. ["g", "r"]. */
  keys?: string[];
  /** Words for the accessible name, e.g. "g then r". */
  shortcut?: string;
  /** Non-navigation entries the palette runs itself. */
  run?: "theme" | "signout" | { project: string };
  note?: string;
}

export interface PaletteGroup {
  heading: string;
  entries: PaletteEntry[];
}

/** Actions a role may take, mirroring the server's own checks (roleCanAct: admin and engineer
 *  decide plans and approvals; inviting is admin-only on the identity service). */
export const PALETTE_ACTIONS: ReadonlyArray<{ id: string; label: string; href: string; roles: KnownRole[]; keywords: string }> = [
  { id: "action-decide", label: "Decide pending approvals", href: "/triage", roles: ["admin", "engineer"], keywords: "approve deny plan pending" },
  { id: "action-invite", label: "Invite a teammate", href: "/settings/team", roles: ["admin"], keywords: "team member add email invite" },
];

export function roleMay(role: string | null | undefined, roles: readonly KnownRole[]): boolean {
  return typeof role === "string" && (roles as readonly string[]).includes(role);
}

export interface PaletteOptions {
  workingHref?: string | null;
  projects?: Array<{ id: string; name: string }>;
  selectedProject?: string | null;
  canSwitchProject?: boolean;
  canSignOut?: boolean;
  /** Entry ids this viewer chose recently, most recent first (E2). */
  recentIds?: string[];
}

export function paletteGroups(role: string | null | undefined, o: PaletteOptions = {}): PaletteGroup[] {
  // E2: sub-routes of the run the viewer is already on are reachable from the
  // palette too, by extending the remembered working href (no invented ids).
  const runBase = o.workingHref?.replace(/\/$/, "") ?? "";
  const projectBase = runBase.split("/runs/")[0];
  const contextPages: PaletteEntry[] = !runBase ? [] : [
    { id: "run-report", label: "Read-only report of this run", value: "run report read only", href: runBase + "/report" },
    { id: "run-checkpoints", label: "Checkpoints of this run", value: "run checkpoints snapshots", href: runBase + "/checkpoints" },
    { id: "run-planning", label: "Assignment planning for this project", value: "project planning assignment", href: projectBase + "/planning" },
    { id: "run-tree", label: "Repository files for this project", value: "project repository tree files", href: projectBase + "/tree" },
  ];
  const goTo: PaletteEntry[] = [
    ...(o.workingHref ? [{ id: "working", label: "Working (current run)", value: "Working current run", href: o.workingHref }] : []),
    ...contextPages,
    ...NAV_COMMANDS.map((c) => ({
      id: c.id,
      label: c.label,
      value: `${c.label} ${c.keywords ?? ""}`.trim(),
      href: c.href,
      keys: ["g", c.key],
      shortcut: shortcutText(c),
    })),
  ];
  const pages = (list: typeof SETTINGS_PAGES): PaletteEntry[] =>
    list.map((c) => ({ id: c.id, label: c.label, value: `${c.label} ${c.keywords ?? ""}`.trim(), href: c.href }));

  const actions: PaletteEntry[] = [
    ...PALETTE_ACTIONS.filter((a) => roleMay(role, a.roles)).map((a) => ({
      id: a.id, label: a.label, value: `${a.label} ${a.keywords}`, href: a.href,
    })),
    { id: "theme", label: "Switch light / dark theme", value: "Switch theme light dark appearance", run: "theme" as const },
    ...(o.canSignOut ? [{ id: "signout", label: "Sign out", value: "Sign out log out", run: "signout" as const }] : []),
  ];

  const groups: PaletteGroup[] = [
    { heading: "Go to", entries: goTo },
    { heading: "Settings", entries: pages(SETTINGS_PAGES) },
    { heading: "More pages", entries: pages(OTHER_PAGES) },
  ];
  const projects = o.projects ?? [];
  if (projects.length > 1 && o.canSwitchProject) {
    groups.push({
      heading: "Switch project",
      entries: projects.map((p) => ({
        id: `project-${p.id}`, label: p.name, value: `project ${p.name} ${p.id}`, run: { project: p.id },
        note: p.id === o.selectedProject ? "current" : undefined,
      })),
    });
  }
  groups.push({ heading: "Actions", entries: actions });
  if (!o.recentIds?.length) return groups;
  // Recent entries move to their own group and are removed from the original
  // one: an id appears once in the dialog, so tests and tab order stay sane.
  const byId = new Map(groups.flatMap((g) => g.entries).map((e) => [e.id, e]));
  const recent = o.recentIds.map((id) => byId.get(id)).filter((e): e is PaletteEntry => !!e).slice(0, 5);
  if (recent.length === 0) return groups;
  const recentIds = new Set(recent.map((e) => e.id));
  return [
    { heading: "Recent", entries: recent },
    ...groups.map((g) => ({ ...g, entries: g.entries.filter((e) => !recentIds.has(e.id)) })),
  ].filter((g) => g.entries.length > 0);
}

/** Subsequence match: every query character must appear in order. Used to
 *  rank cmdk results before cmdk applies its own filtering. */
export function fuzzyScore(value: string, query: string): number {
  const q = query.trim().toLowerCase();
  if (!q) return 0;
  const v = value.toLowerCase();
  let at = -1;
  let score = 0;
  for (const ch of q) {
    const hit = v.indexOf(ch, at + 1);
    if (hit < 0) return -1;
    score += hit === at + 1 ? 2 : 1;
    at = hit;
  }
  return score - q.length * 0.01; // prefix matches sort first
}

/** Stable ranking by fuzzy score; entries with no match keep their order. */
export function rankEntries<T extends { value: string }>(entries: T[], query: string): T[] {
  if (!query.trim()) return entries;
  return entries
    .map((entry, index) => ({ entry, index, score: fuzzyScore(entry.value, query) }))
    .sort((a, b) => b.score - a.score || a.index - b.index)
    .map((x) => x.entry);
}

export function pushRecent(ids: string[], id: string, limit = 8): string[] {
  return [id, ...ids.filter((x) => x !== id)].slice(0, limit);
}
