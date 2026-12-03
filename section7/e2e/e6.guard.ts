/**
 * E6 guard: first-five-minutes exit checks on local build + mocked APIs.
 */
import { expect, test, type Browser } from "@playwright/test";
import {
  installDemoSeedFixture,
  installMocks,
  installOnboardingFixture,
  installReviewDiffFixture,
  installRunCollabFixture,
  installRunDetailFixture,
  installRunsFixtures,
  installSession,
  PRINCIPAL,
} from "./guardFixtures";
import { DEMO_LANDING_QUERY } from "../app/demo/demoEntry";

const DEMO_RUN = "/projects/p1/runs/run-0001";

async function openDemoReplay(browser: Browser) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSession(ctx, "dark");
  await ctx.addInitScript(() => {
    window.localStorage.removeItem("harness.guidedDemo.dismissed");
  });
  const page = await ctx.newPage();
  await installMocks(page);
  await installRunsFixtures(page);
  await installRunDetailFixture(page, { prId: "pr-guard-1", settled: true });
  await installReviewDiffFixture(page);
  await installRunCollabFixture(page);
  await page.goto(`${DEMO_RUN}?${DEMO_LANDING_QUERY}&pane=diff`);
  await page.waitForSelector('[data-testid="demo-replay-banner"]', { timeout: 20_000 });
  return { ctx, page };
}

test.describe("E6 first five minutes", () => {
  test("guided tour finishes in under 90 seconds", async ({ browser }) => {
    const started = Date.now();
    const { ctx, page } = await openDemoReplay(browser);
    const tour = page.getByTestId("guided-demo-tour");
    await expect(tour).toBeVisible();
    await expect(page.getByTestId("guided-demo-progress")).toContainText("Step 1 of 5");
    for (let i = 0; i < 4; i++) {
      await page.getByTestId("guided-demo-next").click();
    }
    await page.getByTestId("guided-demo-done").click();
    await expect(tour).toBeHidden();
    expect(Date.now() - started).toBeLessThan(90_000);
    await page.reload();
    await expect(tour).toBeHidden();
    await ctx.close();
  });

  test("landing reaches replay in two clicks with a seeded session", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await ctx.newPage();
    await installMocks(page);
    await installDemoSeedFixture(page);
    await installRunsFixtures(page);
    await installRunDetailFixture(page, { prId: "pr-guard-1", settled: true });
    await installReviewDiffFixture(page);
    await installRunCollabFixture(page);
    await page.goto("/");
    await expect(page.getByTestId("landing")).toBeVisible();
    await page.evaluate((principal) => {
      window.localStorage.setItem(
        "harness.session",
        JSON.stringify({ token: "g2-local", principal }),
      );
    }, PRINCIPAL);
    await page.getByTestId("landing-demo-cta").click();
    await expect(page).toHaveURL(/\/projects\/p1\/runs\/run-0001\?.*demo=1/, { timeout: 20_000 });
    await expect(page.getByTestId("demo-replay-banner")).toBeVisible();
    await ctx.close();
  });

  test("onboarding checklist actions without a mouse", async ({ browser }) => {
    const ctx = await browser.newContext();
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await installOnboardingFixture(page);
    await page.goto("/onboarding");
    await page.waitForSelector('[data-testid="checklist-items"]', { timeout: 15_000 });
    await page.getByTestId("onboarding-skip").focus();
    await page.getByTestId("checklist-refresh").focus();
    await expect(page.getByTestId("checklist-refresh")).toBeFocused();
    const keyStep = page.locator('[data-testid="checklist-item-api_key_added"] a').first();
    await keyStep.focus();
    await expect(keyStep).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/\/settings\/keys$/);
    await ctx.close();
  });

  test("signed-out landing LCP within 2.0s on the local build", async ({ browser }) => {
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    await page.addInitScript(() => {
      const w = window as Window & { __lcp?: number };
      w.__lcp = 0;
      new PerformanceObserver((list) => {
        const entries = list.getEntries();
        const last = entries[entries.length - 1];
        if (last) w.__lcp = last.startTime;
      }).observe({ type: "largest-contentful-paint", buffered: true });
    });
    await installMocks(page);
    await page.goto("/");
    await expect(page.getByTestId("landing")).toBeVisible();
    await page.waitForTimeout(300);
    const lcp = await page.evaluate(() => (window as Window & { __lcp?: number }).__lcp ?? 9999);
    expect(lcp).toBeGreaterThan(0);
    expect(lcp).toBeLessThan(2000);
    await ctx.close();
  });

  test("pricing and login surfaces teach honest next steps", async ({ browser }) => {
    const ctx = await browser.newContext();
    const page = await ctx.newPage();
    await installMocks(page);
    await page.goto("/pricing");
    await expect(page.getByTestId("pricing-page")).toBeVisible();
    await expect(page.getByTestId("pricing-next")).toContainText("recorded demo");
    await page.goto("/login");
    await expect(page.getByTestId("login-page")).toBeVisible();
    await expect(page.getByRole("button", { name: /Try the demo/i })).toBeVisible();
    await ctx.close();
  });
});