"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
// Classic JSX transform (vitest/esbuild) needs React in scope for the .tsx
// extension; Next's compiler accepts this import too, so one source fits both.
import * as React from "react";
import { clearSession, getToken, getProjectId, getRunId, loadSession } from "@/lib/auth";
import { formatRelativeTime, formatTimestamp } from "@/lib/format";
import { needsYouAction, needsYouHref } from "@/lib/triage";
import { stateLabel } from "../../app/runs/runsApi";
import { useRunList } from "@/components/workspace/useRunList";
import { groupRuns, runRowTitle } from "@/components/workspace/runRows";
import { searchEmptyText, searchRuns, stepRowIndex, unreadRunIds } from "@/lib/shellNav";
import { useEventStream } from "@/lib/useEventStream";
// M14-F1b (raw-03 P2): skip-link behavior + the shared main-content landmark id.
import { MAIN_CONTENT_ID, useSkipTarget } from "@/lib/focus";
// Part 47: unread badge as a plain link (no sound, no popup); renders nothing without a session.
import NotificationBell from "../../app/notifications/NotificationBell";
import { ThemeToggle } from "@/components/ThemeToggle";
import CommandPalette from "@/components/CommandPalette";
import { KeyTour } from "@/components/KeyTour";
import { MENU, SETTINGS_PAGES } from "@/lib/commands";
// E1: shell controls come from the design system (one face, one Toast region).
import { Badge, Button, Input, Select, TabNav, Toaster } from "@/components/ui";

// R2: the sidebar is the run list. Everything that used to be a nav
// destination lives in this footer menu and in the command palette.
// Operability slice 5: the menu's labels come from the same list as the palette (lib/commands).

const GROUPS = [
  { key: "needsYou", label: "Needs you", empty: "Nothing is waiting on a person." },
  { key: "working", label: "Working", empty: "No agent is working right now." },
  { key: "done", label: "Done", empty: "No finished runs yet." },
] as const;

// False for the first page of a visit, so a fresh load keeps the browser's own focus order.
let arrivedByNavigation = false;

// E2: per-viewer client state. Event timestamps come from the live event stream;
// last-viewed times are stored in this browser only (never sent to the server).
const EVENTS_KEY = "harness.runEvents";
const VIEWED_KEY = "harness.runViewed";
function readStore(key: string): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    return JSON.parse(window.localStorage.getItem(key) ?? "{}") as Record<string, string>;
  } catch {
    return {};
  }
}
function writeStore(key: string, value: Record<string, string>): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage can be unavailable (private mode); the in-memory state still works.
  }
}

export default function AppShell({
  children,
  active,
  runId = null,
}: {
  children: React.ReactNode;
  active: string;
  /** The run on screen, so its sidebar row reads as current. */
  runId?: string | null;
}) {
  const router = useRouter();
  const pathname = usePathname();
  // After an in-app page change focus is left on <body>; move it to the main region so
  // keyboard and screen-reader users start in the new page, not at the top of the sidebar.
  useEffect(() => {
    // The document was loaded at another address: this page was reached without a reload.
    const loadedAt = (performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined)?.name;
    const clientSide = arrivedByNavigation || (loadedAt !== undefined && loadedAt !== window.location.href);
    if (clientSide && document.activeElement === document.body) {
      document.getElementById(MAIN_CONTENT_ID)?.focus({ preventScroll: true });
    }
    arrivedByNavigation = true;
  }, []);
  // M14-F1b: skip-link behavior — href fragment + explicit focus move.
  const { skipHref, onSkipActivate } = useSkipTarget(MAIN_CONTENT_ID);
  const list = useRunList(runId);
  const { projects, selectedProjectId: selected } = list;
  const [role, setRole] = useState<string>("viewer");
  const [workingHref, setWorkingHref] = useState<string | null>(null);
  // M14-F2b (raw-03 P2): ≤900px the sidebar becomes an off-canvas drawer.
  // This boolean is the ONLY new JS in the shell — everything else about the
  // responsive behavior is pure CSS media queries in app/globals.css.
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [query, setQuery] = useState("");
  const [lastEvents, setLastEvents] = useState<Record<string, string>>(() => readStore(EVENTS_KEY));
  const [lastViewed, setLastViewed] = useState<Record<string, string>>(() => readStore(VIEWED_KEY));
  useEffect(() => {
    if (!getToken()) {
      router.push("/login");
      return;
    }
    if (loadSession()?.principal.role === "guest") {
      // P-17: a guest is an outside reader; the workspace routes refuse them, the portal does not.
      router.replace("/portal");
      return;
    }
    setRole(loadSession()?.principal.role ?? "viewer");
    // Goal 2: Working jumps to the latest project/run the browser remembers.
    const pid = getProjectId();
    const rid = getRunId();
    if (pid && rid) setWorkingHref(`/projects/${pid}/runs/${rid}`);
  }, [router]);

  // M14-F2b: lock page scroll while the drawer is open (≤900px only — the
  // class is inert on desktop where the media query never applies it).
  useEffect(() => {
    if (!sidebarOpen) return;
    document.body.classList.add("has-open-sidebar");
    return () => document.body.classList.remove("has-open-sidebar");
  }, [sidebarOpen]);

  // E2: unread comes from client event timestamps, compared with this browser's
  // last-visit time. No event timestamp exists on the runs DTO, so we use the
  // real event stream rather than inventing one from createdAt.
  const { events } = useEventStream(selected, getToken());
  useEffect(() => {
    if (events.length === 0) return;
    setLastEvents((prev) => {
      const next = { ...prev };
      let changed = false;
      for (const e of events) {
        if (e.runId && (!next[e.runId] || e.ts > next[e.runId])) {
          next[e.runId] = e.ts;
          changed = true;
        }
      }
      return changed ? next : prev;
    });
  }, [events]);
  useEffect(() => writeStore(EVENTS_KEY, lastEvents), [lastEvents]);
  useEffect(() => writeStore(VIEWED_KEY, lastViewed), [lastViewed]);
  useEffect(() => {
    if (!runId) return;
    setLastViewed((prev) => ({ ...prev, [runId]: new Date().toISOString() }));
  }, [runId]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "b") {
        e.preventDefault();
        setCollapsed((v) => !v);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const filteredRuns = useMemo(() => searchRuns(list.runs, query), [list.runs, query]);
  const grouped = useMemo(() => groupRuns(filteredRuns), [filteredRuns]);
  const unread = useMemo(
    () => new Set(unreadRunIds(list.runs, lastEvents, lastViewed)),
    [list.runs, lastEvents, lastViewed],
  );
  const projectOptions = useMemo(() => {
    const options = projects.map((prj) => ({ value: prj.id, label: prj.name }));
    // A demo-seeded project may not be in /projects yet: keep the switcher
    // showing the current selection instead of a blank box.
    if (selected && !options.some((o) => o.value === selected)) {
      options.push({ value: selected, label: "This project" });
    }
    return options;
  }, [projects, selected]);

  return (
    <div className={`shell${collapsed ? " shell-collapsed" : ""}`}>
      {/* M14-F1b (raw-03 P2): skip link is the FIRST element of the shell so
          it is the very first Tab stop on every page. Hidden until focused
          (see .skip-link in globals.css); lands focus on the main region. */}
      <a className="skip-link" href={skipHref} onClick={onSkipActivate}>
        Skip to content
      </a>
      {/* M14-F2b: mobile top bar. Hidden entirely on desktop (display:none in
          globals.css); ≤900px it carries the hamburger toggle. aria-expanded
          is the machine-readable source of truth for drawer state; the label
          flips with it and the icon-only glyph gets .sr-only text so the
          accessible name stays stable for assistive tech. */}
      <div className="topbar">
        <button
          type="button"
          className="sidebar-toggle"
          data-testid="shell-sidebar-toggle"
          aria-controls="app-sidebar"
          aria-expanded={sidebarOpen}
          onClick={() => setSidebarOpen((v) => !v)}
        >
          <span aria-hidden="true">☰</span>
          <span className="sr-only">{sidebarOpen ? "Close navigation" : "Open navigation"}</span>
        </button>
        <div className="brand">HARNESS</div>
      </div>
      {/* M14-F2b: scrim sits between page and drawer; clicking it closes.
          Rendered only while open, so desktop markup is unchanged. */}
      {sidebarOpen && (
        <div
          className="scrim"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}
      {/* M14-F2b: `open` class slides the drawer in (transform/visibility in
          globals.css). */}
      <aside id="app-sidebar" className={`sidebar${sidebarOpen ? " open" : ""}`}>
        <div className="brand">HARNESS</div>
        <button
          type="button"
          className="sidebar-collapse"
          aria-expanded={!collapsed}
          aria-label={collapsed ? "Expand sidebar (Command B)" : "Collapse sidebar (Command B)"}
          onClick={() => setCollapsed((v) => !v)}
        >
          {collapsed ? "»" : "«"}
        </button>
        <Select
          id="project-select"
          label="Project"
          className="mt-3 mb-2"
          value={selected ?? ""}
          onChange={(e) => list.selectProject(e.target.value)}
          placeholder={projects.length === 0 ? "(no projects yet)" : undefined}
          options={projectOptions}
        />
        <Input
          id="run-search"
          label="Search loaded runs"
          hideLabel
          placeholder="Search loaded runs"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <Link href="/" className={`nav-item${active === "/" ? " active" : ""}`}>
          New run
        </Link>
        <div
          className={`ws-groups${list.loaded ? "" : " is-loading"}`}
          role="navigation"
          aria-label="Run list"
          onKeyDown={(e) => {
            if (e.key !== "j" && e.key !== "k") return;
            e.preventDefault();
            const rows = Array.from((e.currentTarget as HTMLElement).querySelectorAll<HTMLAnchorElement>(".ws-row"));
            const next = stepRowIndex(rows.indexOf(document.activeElement as HTMLAnchorElement), e.key, rows.length);
            if (next >= 0) rows[next]?.focus();
          }}
        >
          {list.error ? (
            <p className="ws-group-empty" role="alert">
              The run list didn’t load: {list.error}{" "}
              <Button onClick={list.retry}>Try again</Button>
            </p>
          ) : !list.loaded ? (
            <>
              <p className="ws-group-empty" role="status">
                Loading runs…
              </p>
              {Array.from({ length: 10 }, (_, i) => (
                <div key={i} className="ws-row-skeleton" aria-hidden="true" />
              ))}
            </>
          ) : query.trim() && filteredRuns.length === 0 ? (
            <p className="ws-group-empty" role="status">{searchEmptyText(list.runs.length)}</p>
          ) : (
            GROUPS.map((g) => {
              const items = grouped[g.key];
              return (
                <section key={g.key} className="ws-group" aria-labelledby={`ws-group-${g.key}`}>
                  <h2 id={`ws-group-${g.key}`} className="ws-group-label">
                    {g.label}
                    <span className="ws-group-count" aria-hidden="true">
                      {items.length}
                    </span>
                  </h2>
                  {items.length === 0 ? (
                    <p className="ws-group-empty">{g.empty}</p>
                  ) : (
                    <ul className="ws-rows">
                      {items.map((run) => {
                        const when = run.startedAt ?? run.createdAt;
                        const goal = list.goals[run.id] ?? null;
                        return (
                          <li key={run.id}>
                            <Link
                              href={needsYouHref(run)}
                              className={`ws-row${run.id === runId ? " active" : ""}`}
                              aria-current={run.id === runId ? "page" : undefined}
                              title={goal ?? undefined}
                              onMouseEnter={() => router.prefetch(needsYouHref(run))}
                              onFocus={() => router.prefetch(needsYouHref(run))}
                            >
                              <span className="ws-row-title">{runRowTitle(goal)}</span>
                              <span className="ws-row-meta">
                                <span className={`ws-dot ${run.status}`} aria-hidden="true" />
                                {unread.has(run.id) && (
                                  <span className="ws-unread" title="New activity since your last visit">
                                    <span aria-hidden="true">●</span><span className="sr-only">New activity</span>
                                  </span>
                                )}
                                {needsYouAction(run) ?? stateLabel(run.status)}
                                <span aria-hidden="true">·</span>
                                <time dateTime={when} title={formatTimestamp(when)}>
                                  {formatRelativeTime(when)}
                                </time>
                              </span>
                            </Link>
                          </li>
                        );
                      })}
                    </ul>
                  )}
                </section>
              );
            })
          )}
        </div>
        <div className="footer">
          <NotificationBell />
          <CommandPalette
            role={role}
            workingHref={workingHref}
            projects={projects}
            selectedProject={selected}
            onSelectProject={list.selectProject}
            onSignOut={() => {
              clearSession();
              router.push("/login");
            }}
          />
          <KeyTour />
          <details className="ws-menu">
            <summary>Menu</summary>
            <nav aria-label="More">
              {MENU.map((a) => (
                <Link key={a.href} href={a.href} className={`nav-item${active === a.href ? " active" : ""}`}>
                  {a.label}
                </Link>
              ))}
            </nav>
          </details>
          <div className="my-2 flex items-center justify-between gap-2">
            <Badge tone="accent">{role}</Badge>
            <ThemeToggle compact />
          </div>
          <Button
            style={{ width: "100%" }}
            onClick={() => {
              clearSession();
              router.push("/login");
            }}
          >
            Sign out
          </Button>
        </div>
      </aside>
      {/* M14-F1b: the skip-link target. tabindex="-1" lets the region take
          programmatic focus (skip link, route-change focus moves) without
          putting it in the Tab order. */}
      <main id={MAIN_CONTENT_ID} tabIndex={-1} className="content">
        {active === "/settings" && (
          <TabNav
            label="Settings sections"
            className="mb-4"
            current={pathname}
            links={[{ href: "/settings", label: "Overview" }, ...SETTINGS_PAGES]}
          />
        )}
        {children}
      </main>
      <Toaster />

    </div>
  );
}
