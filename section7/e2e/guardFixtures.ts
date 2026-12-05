/**
 * G2 guard fixtures — one file, shared by every .guard.ts spec. Local
 * production build only: no compose stack, no paid model, no real login.
 * API origins are fulfilled from Node with a 400 ms delay (E1's fixture
 * timing) and CORS headers so the browser never sees a cross-origin refusal.
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { BrowserContext, Page } from "@playwright/test";

const manifest = JSON.parse(readFileSync(join(process.cwd(), ".next", "prerender-manifest.json"), "utf8"));
// E1's static-route inventory: icon and Next's internal 404 are not product
// routes. /dev/ui is kept to match E1's 26-route count (404 in production).
export const ROUTES: string[] = Object.keys(manifest.routes)
  .filter((r) => r !== "/icon.svg" && r !== "/_not-found")
  .sort();
export const SETTINGS_ROUTES = ROUTES.filter((r) => r.startsWith("/settings"));

const MEMBERS = [
  { id: "mem-1", userId: "user-ada", displayName: "Ada", email: "ada@example.dev", memberType: "human", role: "admin", createdAt: "2026-01-01T00:00:00Z" },
  { id: "mem-2", userId: "user-bo", displayName: "Bo", email: "bo@example.dev", memberType: "human", role: "engineer", createdAt: "2026-01-02T00:00:00Z" },
];

export const PRINCIPAL = { userId: "user-ada", teamId: "team-1", role: "admin" };

/** E3: a run with 40 recorded steps, one of them a refusal. */
export const LONG_RUN_STEPS = Array.from({ length: 40 }, (_, i) => ({
  seq: i + 1,
  type: i === 7 ? "tool_result" : i % 3 === 0 ? "tool_call" : "plan_approved",
  ts: "2026-12-01T00:00:00Z",
  ...(i === 1
    ? { detail: { approvedBy: "Sara" } }
    : i === 7
    ? { reason: "path outside the approved scope", detail: { name: "bash", path: "src/secret.py", ok: false, error: "not in scope" } }
    : i % 3 === 0
      ? { detail: { callId: "c" + i, name: "bash", command: "pytest -q" } }
      : { detail: { callId: "c" + i, name: "bash", ok: true } }),
}));

export const DEMO_RUNS = Array.from({ length: 10 }, (_, i) => ({
  id: `run-${String(i + 1).padStart(4, "0")}`,
  projectId: "p1",
  status: "executing",
  goal: i === 0 ? "Fix the login bug" : `Improve report ${i + 1}`,
  createdAt: "2026-12-01T00:00:00Z",
  startedAt: "2026-12-01T00:01:00Z",
  finishedAt: null,
}));

/** E2-only overrides, registered AFTER installMocks so they win. */
export async function installTreeFixture(page: Page) {
  await page.route(/\/api\/v1\/sandbox\/[^/]+\/tree(\?.*)?$/, (route) => route.fulfill({
    status: 200, contentType: "application/json", headers: cors(),
    body: JSON.stringify({ path: "", entries: [
      { name: "src", type: "dir", size: 0 },
      { name: "retry.py", type: "file", size: 120 },
      { name: "README.md", type: "file", size: 80 },
    ] }),
  }));
}

const GUARD_PR_ID = "pr-guard-1";

const GUARD_UNIFIED_DIFF = [
  "diff --git a/src/retry.py b/src/retry.py",
  "--- a/src/retry.py",
  "+++ b/src/retry.py",
  "@@ -1,3 +1,4 @@",
  " def retry():",
  "-    return 1",
  "+    return 2",
  "@@ -8,3 +9,4 @@",
  " def other():",
  "-    return 0",
  "+    return 3",
  "diff --git a/README.md b/README.md",
  "--- a/README.md",
  "+++ b/README.md",
  "@@ -1,2 +1,2 @@",
  "-old",
  "+new",
].join("\n");

const GUARD_PLAN = {
  goal: "Fix the login bug",
  steps: ["Read the auth module", "Patch retry logic"],
};

/** Run-page polls that must return real shapes (not the generic bodyFor stub). */
export async function installRunCollabFixture(page: Page, runId = "run-0001", projectId = "p1") {
  await page.route(`**/api/v1/orchestrator/runs/${runId}/presence`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ mode: "off", notice: "", participants: [] }),
    }),
  );
  await page.route(`**/api/v1/orchestrator/runs/${runId}/synthesis`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ children: [], conflicts: [] }),
    }),
  );
  await page.route(`**/api/v1/orchestrator/runs/${runId}/approvals`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ approvals: [] }),
    }),
  );
  await page.route(`**/api/v1/orchestrator/runs/${runId}/plan/versions`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ versions: [], latestVersion: null }),
    }),
  );
  await page.route(new RegExp(`/api/v1/sandbox/${projectId}/checkpoints(\\?.*)?$`), (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ items: [] }),
    }),
  );
}

export async function installRunDetailFixture(page: Page, opts: { prId?: string | null; settled?: boolean } = {}) {
  const prId = opts.prId === undefined ? null : opts.prId;
  const settled = opts.settled === true;
  await page.route(/\/api\/v1\/orchestrator\/runs\/run-\d+\/plan$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify(GUARD_PLAN),
    }),
  );
  await page.route(/\/api\/v1\/orchestrator\/runs\/run-\d+$/, (route) => {
    const id = new URL(route.request().url()).pathname.split("/").pop() as string;
    const body = id === "run-0001"
      ? { runId: id, state: settled ? "completed" : "executing", planId: "plan-1", planApproved: true,
          isHumanEditing: false, executing: !settled, engineMode: "replay", costUsd: settled ? 0.42 : 0.01,
          estimatedCostUsd: settled ? 0.5 : 0.02, prId, url: prId ? "https://example.test/pull/1" : null,
          steps: LONG_RUN_STEPS, budget: { degraded: false },
          lifecycle: { phase: settled ? "completed" : "executing", cancelConfirmed: false, mutationPossible: !settled,
            userStatus: settled ? "Done" : "Working" } }
      : { runId: id, state: "executing", planId: "plan-1", planApproved: true, isHumanEditing: false,
          executing: true, engineMode: "live", costUsd: 0.01, estimatedCostUsd: 0.02,
          prId: null, url: null, steps: [], budget: { degraded: false },
          lifecycle: { phase: "executing", cancelConfirmed: false, mutationPossible: true, userStatus: "Working" } };
    return route.fulfill({ status: 200, contentType: "application/json", headers: cors(), body: JSON.stringify(body) });
  });
}

/** E6: POST /demo/seed returns a completed replay graph (no live stack). */
/** E6: onboarding checklist + signal probes return stable shapes. */
export async function installOnboardingFixture(page: Page) {
  await page.route("**/api/v1/onboarding/checklist", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        items: [
          { id: "connect_github", title: "Connect GitHub", description: "Link the repo.", done: false },
          { id: "api_key_added", title: "Add a provider key", description: "Keys live in settings.", done: false },
          { id: "first_run", title: "Start your first run", description: "Propose a goal on home.", done: false },
          { id: "guided_demo", title: "Open the guided demo", description: "Recorded replay.", done: false },
        ],
      }),
    }),
  );
  await page.route("**/api/v1/github/connection", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ connected: false }),
    }),
  );
  await page.route(/\/api\/v1\/keys(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ items: [] }),
    }),
  );
  await page.route(/\/api\/v1\/teams\/[^/]+\/members$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ items: [{ id: "m1" }] }),
    }),
  );
}

export async function installDemoSeedFixture(page: Page) {
  await page.route("**/api/v1/orchestrator/demo/seed", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    await route.fulfill({
      status: 201,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        projectId: "p1",
        projectName: "Guard demo",
        repoFullName: "local/demo-repo",
        runId: "run-0001",
        state: "completed",
        planId: "plan-1",
        prId: GUARD_PR_ID,
        prUrl: "https://example.test/pull/1",
        costUsd: 0.42,
        replay: true,
      }),
    });
  });
}

const GUARD_PENDING_APPROVAL = {
  id: "approval-guard-1",
  runId: "run-0001",
  action: "modify" as const,
  paths: ["src/retry.py"],
  summary: "Change retry backoff",
  digest: "digest-guard",
  state: "pending" as const,
  requester: "user-bo",
  decidedBy: null,
  decidedAt: null,
  outcome: null,
  expiresAt: "2099-01-01T00:00:00Z",
};

/** E7: presence, roster, and a pending approval for multiplayer UI slices. */
export async function installE7MultiplayerFixture(
  page: Page,
  runId = "run-0001",
  opts: { handoffTo?: string } = {},
) {
  await page.route(`**/api/v1/orchestrator/runs/${runId}/presence`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        mode: "full",
        notice: "",
        participants: [
          {
            userId: "user-ada",
            role: "admin",
            isLeader: true,
            self: true,
            announcement: "",
            presence: { status: "online" },
          },
          {
            userId: "user-bo",
            role: "engineer",
            isLeader: false,
            self: false,
            announcement: "typing direction in the composer",
            presence: { status: "online" },
          },
        ],
      }),
    }),
  );
  await page.route(`**/api/v1/orchestrator/runs/${runId}/participants`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        leader: "Sara",
        participants: [
          { userId: "user-ada", role: "leader" },
          { userId: "user-bo", role: "participant" },
        ],
        pendingHandoff: opts.handoffTo
          ? { id: "handoff-guard-1", from: "user-ada", to: opts.handoffTo }
          : null,
      }),
    }),
  );
  await page.route(`**/api/v1/orchestrator/runs/${runId}/approvals`, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ approvals: [GUARD_PENDING_APPROVAL] }),
    }),
  );
}

/** E7: guest portal project list + runs visible only inside granted project. */
export async function installPortalGuestFixture(page: Page) {
  await page.route("**/api/v1/portal/projects", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ items: [{ id: "p1", name: "Client project" }] }),
    }),
  );
  await page.route(/\/api\/v1\/orchestrator\/runs\/run-other(\?.*)?$/, (route) =>
    route.fulfill({
      status: 404,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ message: "Run not found" }),
    }),
  );
}

/** E7: inbox unread count for the shell bell. */
export async function installNotificationsFixture(page: Page) {
  await page.route(/\/api\/v1\/notifications\/unread-count(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ unread: 2, urgentUnread: 1 }),
    }),
  );
  await page.route(/\/api\/v1\/notifications(\?.*)?$/, (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        items: [
          {
            id: "n1",
            kind: "approval",
            state: "unread",
            urgent: true,
            summaryCode: "NEEDS_APPROVAL",
            count: 1,
            updatedAt: "2026-12-01T00:00:00Z",
            delivery: "in_app",
          },
        ],
        nextCursor: null,
      }),
    }),
  );
}

/** E5: review service returns a two-file diff for the guard run page. */
export async function installReviewDiffFixture(page: Page, prId = GUARD_PR_ID) {
  await page.route(`**/api/v1/reviews/${prId}`, (route) => {
    if (route.request().method() !== "GET") return route.continue();
    return route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        prId,
        prUrl: "https://example.test/pull/1",
        reviewStatus: "pending",
        approvedBy: null,
        changedFiles: [
          { path: "src/retry.py", additions: 1, deletions: 1 },
          { path: "README.md", additions: 1, deletions: 1 },
        ],
        riskFlags: [],
        testResults: [{ name: "npm test", status: "pass", pass_count: 1, fail_count: 0, summary: "" }],
        summary: { sections: [{ label: "Summary", text: "Guard fixture." }] },
        diff: GUARD_UNIFIED_DIFF,
      }),
    });
  });
  await page.route(`**/api/v1/reviews/${prId}/comments`, (route) =>
    route.fulfill({ status: 200, contentType: "application/json", headers: cors(), body: "[]" }),
  );
}

export async function installRunsFixtures(page: Page) {
  await page.route(/\/api\/v1\/orchestrator\/runs(\?.*)?$/, (route) => route.fulfill({
    status: 200, contentType: "application/json",
    headers: cors(), body: JSON.stringify({ items: DEMO_RUNS, nextCursor: null, total: DEMO_RUNS.length }),
  }));
  await page.route(/\/api\/v1\/projects(\?.*)?$/, (route) => route.fulfill({
    status: 200, contentType: "application/json",
    headers: cors(), body: JSON.stringify({ items: [{ id: "p1", name: "Demo project" }] }),
  }));
}

export async function installSession(context: BrowserContext, theme: "dark" | "light") {
  await context.addInitScript((t) => {
    window.localStorage.setItem("harness.session", JSON.stringify({
      token: "g2-local",
      principal: { userId: "user-ada", teamId: "team-1", role: "admin" },
    }));
    window.localStorage.setItem("harness.theme", t);
  }, theme);
}

export function bodyFor(path: string): unknown {
  if (/\/api\/v1\/orchestrator\/runs\/[^/]+\/presence$/.test(path)) {
    return { mode: "off", notice: "", participants: [] };
  }
  if (/\/api\/v1\/orchestrator\/runs\/[^/]+\/synthesis$/.test(path)) {
    return { children: [], conflicts: [] };
  }
  if (/\/api\/v1\/orchestrator\/runs\/[^/]+\/approvals$/.test(path)) {
    return { approvals: [] };
  }
  if (/\/api\/v1\/orchestrator\/runs\/[^/]+\/plan$/.test(path)) return GUARD_PLAN;
  if (/\/api\/v1\/teams\/[^/]+\/members$/.test(path)) return { items: MEMBERS };
  if (/\/api\/v1\/teams\/[^/]+\/invites/.test(path)) return { items: [] };
  if (path.includes("/api/v1/models/spend")) {
    return {
      totals: { inputTokens: 100, outputTokens: 50, costUsd: 0.01 },
      byModel: [{ model: "stub", costUsd: 0.01, tokens: 150 }],
      byDay: [{ day: "2026-12-01", costUsd: 0.01 }],
    };
  }
  if (path.includes("/api/v1/models/catalog")) {
    return [{ name: "local", kind: "local", label: "Local", protocol: "openai", models: ["stub"] }];
  }
  if (path.includes("/api/v1/models/prefs")) {
    return { primaryModel: "stub", reviewerModel: "stub", reasoningEffort: "medium" };
  }
  const bucket = { decisions: 10, approvals: 8, withSignal: 8, blind: 0, unknownSignal: 0, rate: 0 };
  if (path.includes("/api/v1/review-kpi/blind-approval")) {
    return { window: 100, minSample: 5, overall: bucket, byRendering: { technical: bucket } };
  }
  if (/\/api\/v1\/reviews\/[^/]+\/comments$/.test(path)) return [];
  if (path.includes("/api/v1/onboarding/checklist")) return { items: [] };
  if (path.includes("/api/v1/billing/state")) return { plan: "free", tier: "free" };
  if (path.includes("/api/v1/billing/plan")) return { tiers: [] };
  if (path.includes("/api/v1/notifications")) return { items: [], unread: 0 };
  return { items: [], total: 0, count: 0, runs: [], projects: [], keys: [],
    approvals: [], participants: [], members: [], conflicts: [], events: [], reopened: [],
    deliveredUpTo: 0, placements: [], proposal: { placements: [] },
    control: { isHolder: false, holderUserId: null, leaseExpiresAt: null, queue: [] },
    data: { conflicts: [] }, session: { ownerUserId: "user-ada", participants: [] },
    isHolder: false, holderUserId: null, leaseExpiresAt: null, queue: [], queuedInstructions: [],
    ownerUserId: "user-ada",
    viewer: { userId: "user-ada", isHolder: false, canAcquire: false, canRequest: false, canSuggest: false, queuePosition: null },
    suggestions: [], instructions: [], notes: [], tasks: [] };
}

export async function installMocks(page: Page) {
  await page.routeWebSocket(/\/api\/v1\/(ws|events|collab)/, (ws) => ws.close());
  await page.route(/(localhost|127\.0\.0\.1):(8001|8002|8003|8004|8005|8006|8008)\//, async (route) => {
    const url = new URL(route.request().url());
    if (route.request().method() === "OPTIONS") {
      await route.fulfill({ status: 204, headers: cors() });
      return;
    }
    await new Promise((r) => setTimeout(r, 400));
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify(bodyFor(url.pathname)),
    });
  });
}

function cors() {
  return {
    "access-control-allow-origin": "*",
    "access-control-allow-headers": "*",
    "access-control-allow-methods": "GET,POST,PUT,PATCH,DELETE,OPTIONS",
  };
}

export function watchHydration(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (m) => {
    if (m.type() !== "error") return;
    const text = m.text();
    if (/#418|hydrat|did not match|Text content does not match/i.test(text)) errors.push(text);
  });
  page.on("pageerror", (e) => {
    const text = String(e);
    if (/#418|hydrat|did not match/i.test(text)) errors.push(text);
  });
  return errors;
}

/** E9: spend dashboard with headline, model bars, by-day chart, and CSV rows. */
export async function installE9SpendFixture(page: Page) {
  await page.route(/\/api\/v1\/models\/spend(\?.*)?$/, async (route) => {
    await new Promise((r) => setTimeout(r, 80));
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({
        totals: { inputTokens: 12_000, outputTokens: 34_000, costUsd: 4.56 },
        byModel: [
          { model: "stub-fast", costUsd: 3.1, tokens: 30_000 },
          { model: "stub-deep", costUsd: 1.46, tokens: 16_000 },
        ],
        byDay: [
          { day: "2026-11-28", costUsd: 1.2 },
          { day: "2026-11-29", costUsd: 2.0 },
          { day: "2026-12-01", costUsd: 1.36 },
        ],
        byRun: [
          { runId: "run-0001", costUsd: 2.8, goal: "Fix the login bug" },
          { runId: "run-0002", costUsd: 1.76, goal: null },
        ],
      }),
    });
  });
}

const E9_CHECKPOINT = {
  sha: "abc1234567890abcdef1234567890abcdef12",
  message: "checkpoint: edit batch 1",
  createdAt: "2026-12-01T12:00:00Z",
  taskId: "run-0001",
};

/** E9: checkpoints list + diff text for the snapshots page. */
export async function installE9CheckpointsFixture(page: Page, projectId = "p1") {
  await page.route(
    new RegExp(`/api/v1/sandbox/${projectId}/checkpoints/[^/]+/diff`),
    (route) =>
      route.fulfill({
        status: 200,
        contentType: "text/plain",
        headers: cors(),
        body: "diff --git a/src/retry.py b/src/retry.py\n--- a/src/retry.py\n+++ b/src/retry.py\n",
      }),
  );
  await page.route(new RegExp(`/api/v1/sandbox/${projectId}/checkpoints(\\?.*)?$`), (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: cors(),
      body: JSON.stringify({ items: [E9_CHECKPOINT] }),
    }),
  );
}

/** E9: register spend + checkpoint mocks (tree uses installTreeFixture). */
export async function installE9HouseFixtures(page: Page, projectId = "p1") {
  await installE9SpendFixture(page);
  await installE9CheckpointsFixture(page, projectId);
}

export async function installSessionWithProject(context: BrowserContext, theme: "dark" | "light") {
  await installSession(context, theme);
  await context.addInitScript(() => {
    window.localStorage.setItem("harness.projectId", "p1");
    window.localStorage.setItem("harness.runId", "run-0001");
  });
}

export async function installCls(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { __cls: number; __clsSources: unknown[] };
    w.__cls = 0;
    w.__clsSources = [];
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) {
        const shift = entry as PerformanceEntry & {
          hadRecentInput?: boolean; value: number;
          sources?: Array<{ node?: Element | null; previousRect: DOMRectReadOnly; currentRect: DOMRectReadOnly }>;
        };
        if (shift.hadRecentInput) continue;
        w.__cls += shift.value;
        if (shift.value > 0.005) {
          w.__clsSources.push({ value: shift.value, sources: (shift.sources ?? []).map((s) => ({
            cls: String(s.node?.className ?? "").slice(0, 80),
            tag: s.node?.tagName ?? "",
            from: [s.previousRect.y, s.previousRect.height], to: [s.currentRect.y, s.currentRect.height],
          })) });
        }
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
}

export async function readCls(page: Page): Promise<number> {
  return page.evaluate(() => (window as unknown as { __cls: number }).__cls ?? 0);
}

export async function overflow(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
}
