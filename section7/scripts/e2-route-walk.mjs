/**
 * E2 keyboard-walk recording: ten runs navigated in the sidebar, dark and
 * light, on a local production build with mocked APIs. No model call.
 *
 *   cd section7 && npm run build && node scripts/e2-route-walk.mjs
 */
import { chromium } from "@playwright/test";
import { spawn } from "node:child_process";
import { mkdirSync, renameSync } from "node:fs";

const PORT = Number(process.env.E2_PORT ?? "3203");
const BASE = "http://127.0.0.1:" + PORT;
const OUT = "../docs/briefs/evidence/ui-e/e2/video";
mkdirSync(OUT, { recursive: true });

const runs = Array.from({ length: 10 }, (_, i) => ({
  id: "run-" + String(i + 1).padStart(4, "0"),
  projectId: "p1", status: "executing",
  goal: i === 0 ? "Fix the login bug" : "Improve report " + (i + 1),
  createdAt: "2026-12-01T00:00:00Z", startedAt: "2026-12-01T00:01:00Z", finishedAt: null,
}));
const aggregate = (id) => ({
  runId: id, state: "executing", planId: "plan-1", planApproved: true,
  isHumanEditing: false, executing: true, engineMode: "live",
  costUsd: 0.01, estimatedCostUsd: 0.02, prId: null, url: null,
  steps: [], budget: { degraded: false },
  lifecycle: { phase: "executing", cancelConfirmed: false, mutationPossible: true, userStatus: "Working" },
});

const next = spawn("npx", ["next", "start", "-p", String(PORT)], { cwd: process.cwd(), stdio: "ignore" });
let browser;
try {
  for (let i = 0; i < 60; i++) {
    try { const r = await fetch(BASE); if (r.status < 500) break; } catch {}
    await new Promise((r) => setTimeout(r, 500));
  }
  browser = await chromium.launch();
  for (const theme of ["dark", "light"]) {
    const ctx = await browser.newContext({
      viewport: { width: 1280, height: 800 },
      recordVideo: { dir: OUT, size: { width: 1280, height: 800 } },
    });
    await ctx.addInitScript((t) => {
      localStorage.setItem("harness.session", JSON.stringify({
        token: "e2-local", principal: { userId: "user-ada", teamId: "team-1", role: "admin" },
      }));
      localStorage.setItem("harness.theme", t);
    }, theme);
    const page = await ctx.newPage();
    await page.routeWebSocket(/\/api\/v1\/(ws|events|collab)/, (ws) => ws.close());
    await page.route(/(localhost|127\.0\.0\.1):(8001|8002|8003|8004|8005|8006|8008)\//, async (route) => {
      const url = new URL(route.request().url());
      if (route.request().method() === "OPTIONS") {
        await route.fulfill({ status: 204, headers: { "access-control-allow-origin": "*" } });
        return;
      }
      const p = url.pathname;
      let body = { items: [], total: 0 };
      if (/\/api\/v1\/orchestrator\/runs(\?.*)?$/.test(p)) body = { items: runs, nextCursor: null };
      else if (/\/api\/v1\/projects(\?.*)?$/.test(p)) body = { items: [{ id: "p1", name: "Demo project" }] };
      else if (/\/api\/v1\/orchestrator\/runs\/run-\d+$/.test(p)) body = aggregate(p.split("/").pop());
      else if (/\/api\/v1\/teams\/[^/]+\/members$/.test(p)) body = { items: [] };
      await route.fulfill({
        status: 200, contentType: "application/json",
        headers: { "access-control-allow-origin": "*" }, body: JSON.stringify(body),
      });
    });
    await page.goto(BASE + "/runs");
    await page.waitForSelector(".ws-row", { timeout: 20_000 });
    for (let i = 0; i < runs.length; i++) {
      await page.locator(".ws-row").nth(i).focus();
      await page.keyboard.press("Enter");
      await page.waitForURL(/\/runs\/run-\d{4}/, { timeout: 20_000 });
      await page.waitForSelector(".ws-run", { timeout: 20_000 });
      await page.waitForTimeout(120);
      await page.goBack();
      await page.waitForSelector(".ws-row", { timeout: 20_000 });
    }
    const video = page.video();
    await ctx.close();
    if (video) {
      const from = await video.path();
      renameSync(from, OUT + "/e2-walk-" + theme + ".webm");
    }
    console.log("[e2-video] " + theme + ": 10 runs navigated by keyboard");
  }
} finally {
  if (browser) await browser.close();
  next.kill("SIGTERM");
}
