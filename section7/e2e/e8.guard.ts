/**
 * E8 guard: phone shell (sheet pane, drawer), triage, overflow, reduced motion,
 * per-route landmark inventory (sr-journey prep).
 */
import AxeBuilder from "@axe-core/playwright";
import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test, type Browser } from "@playwright/test";
import {
  ROUTES,
  installMocks,
  installReviewDiffFixture,
  installRunCollabFixture,
  installRunDetailFixture,
  installRunsFixtures,
  installSession,
  overflow,
} from "./guardFixtures";

const RUN = "/projects/p1/runs/run-0001";

async function openRunPhone(browser: Browser, pane: string | null = "diff") {
  const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
  await installSession(ctx, "dark");
  const page = await ctx.newPage();
  await installMocks(page);
  await installRunsFixtures(page);
  await installRunDetailFixture(page, { prId: "pr-guard-1" });
  await installReviewDiffFixture(page);
  await installRunCollabFixture(page);
  const qs = pane ? `?pane=${pane}` : "";
  await page.goto(RUN + qs);
  if (pane) {
    await page.waitForSelector("[data-testid=run-pane-sheet]", { state: "visible", timeout: 20_000 });
  } else {
    await page.waitForSelector("#ws-composer-input", { timeout: 20_000 });
  }
  return { ctx, page };
}

/** Marketing and auth pages use their own layout (no AppShell main landmark). */
const ROUTES_WITHOUT_MAIN = new Set([
  "/auth/sso/callback",
  "/demo",
  "/dev/ui",
  "/notifications/unsubscribe",
  "/portal",
]);

test.describe("E8 accessibility phone and polish", () => {
  test("run side pane opens as a bottom sheet on phone", async ({ browser }) => {
    const { ctx, page } = await openRunPhone(browser, "diff");
    const sheet = page.getByTestId("run-pane-sheet");
    await expect(sheet).toBeVisible();
    await expect(page.getByTestId("run-pane-sheet-body")).toBeVisible();
    await expect(page.locator(".ws-pane-aside")).toBeHidden();
    await sheet.getByRole("button", { name: "Close" }).click();
    await expect(sheet).toBeHidden();
    await ctx.close();
  });

  test("composer stays in the dock with safe-area padding", async ({ browser }) => {
    const { ctx, page } = await openRunPhone(browser, null);
    const dock = page.locator(".ws-dock");
    await expect(dock).toBeVisible();
    const padding = await dock.evaluate((el) => getComputedStyle(el).paddingBottom);
    expect(padding).not.toBe("0px");
    await expect(page.locator("#ws-composer-input")).toBeVisible();
    await ctx.close();
  });

  test("sidebar opens as a drawer from the top bar", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await page.goto("/");
    await page.getByTestId("shell-sidebar-toggle").click();
    await expect(page.locator("#app-sidebar")).toHaveClass(/open/);
    await ctx.close();
  });

  test("public pages expose skip link and main landmark", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    const page = await ctx.newPage();
    for (const route of ["/login", "/pricing", "/docs"]) {
      await page.goto(route);
      await expect(page.locator(".skip-link")).toBeVisible();
      await expect(page.locator("#main-content")).toBeVisible();
    }
    await ctx.close();
  });

  test("phone triage inbox uses the phone layout", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await page.goto("/triage");
    await expect(page.getByTestId("phone-triage")).toBeVisible();
    await expect(page.locator(".phone-triage")).toBeVisible();
    await ctx.close();
  });

  test("no horizontal scroll at 320 and 375 on primary routes", async ({ browser }) => {
    const sample = ["/", "/runs", "/triage", "/pricing", "/login", "/notifications", RUN];
    const bad: string[] = [];
    for (const width of [320, 375]) {
      const ctx = await browser.newContext({ viewport: { width, height: 812 } });
      await installSession(ctx, "dark");
      const page = await ctx.newPage();
      await installMocks(page);
      await installRunsFixtures(page);
      await installRunDetailFixture(page);
      for (const route of sample) {
        await page.goto(route);
        await page.waitForTimeout(400);
        const px = await overflow(page);
        if (px > 0) bad.push(`${width}px ${route} +${px}px`);
      }
      await ctx.close();
    }
    expect(bad, bad.join("\n")).toEqual([]);
  });

  test("reduced motion keeps sheet content visible", async ({ browser }) => {
    const { ctx, page } = await openRunPhone(browser, "diff");
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.reload();
    await page.waitForSelector("[data-testid=run-pane-sheet]", { timeout: 20_000 });
    await expect(page.getByTestId("run-pane-sheet-body")).toContainText(/Diff|file/i);
    const duration = await page.evaluate(() => {
      const el = document.querySelector("dialog[data-testid=run-pane-sheet]");
      return el ? getComputedStyle(el).transitionDuration : "";
    });
    expect(duration.split(",").every((d) => parseFloat(d) <= 0.02)).toBe(true);
    await ctx.close();
  });

  test("axe clean on phone for run and triage (dark)", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await installRunDetailFixture(page, { prId: "pr-guard-1" });
    await installReviewDiffFixture(page);
    await installRunCollabFixture(page);
    const bad: string[] = [];
    for (const route of [RUN + "?pane=diff", "/triage"]) {
      await page.goto(route);
      await page.waitForTimeout(500);
      const axe = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa"])
        .disableRules(["document-title", "html-has-lang"])
        .analyze();
      if (axe.violations.length) {
        bad.push(route + ": " + axe.violations.map((v) => v.id).join(","));
      }
    }
    await ctx.close();
    expect(bad, bad.join("\n")).toEqual([]);
  });

  test("sr journey route inventory covers every static route", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    const rows: string[] = [
      "| Route | Title | Main landmark | Skip link |",
      "|---|---|---|---|",
    ];
    const missing: string[] = [];
    for (const route of ROUTES) {
      await page.goto(route);
      await page.waitForLoadState("domcontentloaded");
      await page.waitForTimeout(300);
      const title = await page.title();
      const main = await page.locator(`#${"main-content"}`).count();
      const skip = await page.locator(".skip-link").count();
      if (!main && !ROUTES_WITHOUT_MAIN.has(route)) missing.push(route);
      rows.push(`| ${route} | ${title.replace(/\|/g, "/")} | ${main ? "yes" : "no"} | ${skip ? "yes" : "no"} |`);
    }
    await ctx.close();
    expect(missing, missing.join(", ")).toEqual([]);
    const md = `# SR journey route inventory — ${new Date().toISOString().slice(0, 10)}

Automated pass from \`e8.guard.ts\` (local build, mocked APIs, 375px). **Not** a VoiceOver/NVDA recording.

${rows.join("\n")}
`;
    const out = join(process.cwd(), "..", "docs", "briefs", "evidence", "ui-e", `sr-journey-routes-${new Date().toISOString().slice(0, 10)}.md`);
    writeFileSync(out, md);
    expect(ROUTES.length).toBeGreaterThan(20);
  });
});