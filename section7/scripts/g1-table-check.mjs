/**
 * G1 — phone-width table check. Local production build, no compose stack:
 * API origins are fulfilled from Node so the browser never needs a backend.
 *
 *   cd section7 && npm run build && node scripts/g1-table-check.mjs
 *
 * G1_LEGACY_CSS=1 injects the old 640px/.table-scroll rules to prove the
 * assertion fails when the layout change is reverted (negative control).
 */
import { chromium } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { spawn } from "node:child_process";
import { mkdirSync } from "node:fs";

const PORT = Number(process.env.G1_PORT || "3101");
const BASE = "http://127.0.0.1:" + PORT;
const OUT = "../docs/briefs/evidence/ui-e/g1";
const LEGACY = process.env.G1_LEGACY_CSS === "1";
mkdirSync(OUT, { recursive: true });

const MEMBERS = [
  { id: "mem-1", userId: "user-ada", displayName: "Ada", email: "ada@example.dev", memberType: "human", role: "admin", createdAt: "2026-01-01T00:00:00Z" },
  { id: "mem-2", userId: "user-bo", displayName: "Bo", email: "bo@example.dev", memberType: "human", role: "engineer", createdAt: "2026-01-02T00:00:00Z" },
];
const LEGACY_CSS = ".table-scroll { overflow-x: auto !important; } " +
  ".table-scroll table { min-width: 640px !important; } " +
  ".table-scroll th:first-child, .table-scroll td:first-child { position: sticky !important; left: 0; }";

const next = spawn("npx", ["next", "start", "-p", String(PORT)], {
  cwd: process.cwd(), stdio: ["ignore", "pipe", "pipe"],
});
next.stdout.on("data", (d) => process.stdout.write("[next] " + d));
next.stderr.on("data", (d) => process.stdout.write("[next!] " + d));

const failures = [];
let browser;
try {
  for (let i = 0; i < 60; i++) {
    try { const r = await fetch(BASE); if (r.status < 500) break; } catch {}
    await new Promise((r) => setTimeout(r, 500));
  }
  browser = await chromium.launch();
  for (const theme of ["dark", "light"]) {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 }, colorScheme: theme });
    await ctx.addInitScript((t) => {
      window.localStorage.setItem("harness.session", JSON.stringify({
        token: "g1-local",
        principal: { userId: "user-ada", teamId: "team-1", role: "admin" },
      }));
      window.localStorage.setItem("harness.theme", t);
    }, theme);
    const page = await ctx.newPage();
    await page.routeWebSocket(/\/api\/v1\/ws\//, (ws) => ws.close());
    await page.route(/(localhost|127\.0\.0\.1):(8001|8002|8003|8004|8005|8006|8008)\//, async (route) => {
      const path = new URL(route.request().url()).pathname;
      let body = { items: [] };
      if (/\/api\/v1\/teams\/[^/]+\/members$/.test(path)) body = { items: MEMBERS };
      else if (/\/api\/v1\/teams\/[^/]+\/invites/.test(path)) body = { items: [] };
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(body) });
    });

    for (const width of [375, 1440]) {
      await page.setViewportSize({ width, height: width === 375 ? 812 : 900 });
      await page.goto(BASE + "/settings/team");
      await page.waitForSelector('[data-testid="role-select-user-bo"]', { timeout: 20_000 });
      if (LEGACY && width === 375) await page.addStyleTag({ content: LEGACY_CSS });
      await page.waitForTimeout(250);

      const box = await page.getByTestId("role-select-user-bo").boundingBox();
      const metrics = await page.evaluate(() => ({
        theme: document.documentElement.getAttribute("data-theme"),
        pageOverflow: document.documentElement.scrollWidth - window.innerWidth,
        tableOverflow: [...document.querySelectorAll(".table-scroll")].map((el) => el.scrollWidth - el.clientWidth),
      }));
      const roleVisible = !!box && box.x >= 0 && box.x + box.width <= width + 0.5;
      const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      const label = "team " + width + " " + theme;
      console.log("[g1] " + label + " role=" + JSON.stringify(box) + " metrics=" + JSON.stringify(metrics) + " axe=" + axe.violations.length);
      if (width === 375 && !roleVisible) failures.push(label + ": Role outside viewport " + JSON.stringify(box));
      if (metrics.pageOverflow > 0) failures.push(label + ": page overflow " + metrics.pageOverflow + "px");
      if (metrics.tableOverflow.some((n) => n > 0)) failures.push(label + ": table scroll " + JSON.stringify(metrics.tableOverflow));
      if (axe.violations.length) failures.push(label + ": axe " + axe.violations.map((v) => v.id).join(","));
      const suffix = LEGACY ? "-legacy" : "";
      await page.screenshot({ path: OUT + "/team-" + width + "-" + theme + suffix + ".png", fullPage: true });
    }
    await ctx.close();
  }
} finally {
  if (browser) await browser.close();
  next.kill("SIGTERM");
}
console.log("[g1] " + (LEGACY ? "legacy control" : "current layout") + " failures: " + (failures.length ? JSON.stringify(failures) : "none"));
if (failures.length) process.exitCode = 1;
