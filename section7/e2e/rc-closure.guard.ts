/**
 * RC closure smoke on :3011 — requires harness-rc stack + ui-e1 image.
 * Run: E2E_BASE_URL=http://localhost:3011 npx playwright test -c playwright.guard.config.ts \
 *      e2e/rc-closure.guard.ts --trace off
 *
 * Uses G2_BASE_URL when set (local build); else E2E_BASE_URL for RC.
 */
import { expect, test } from "@playwright/test";
import { journeyEmail, loginViaUi } from "./support";

const BASE = process.env.G2_BASE_URL ?? process.env.E2E_BASE_URL ?? "http://localhost:3011";

test.describe("RC closure smoke", () => {
  test.skip(!BASE.includes("3011"), "RC smoke runs against :3011");

  test("login, demo seed, and diff pane on RC", async ({ page }) => {
    test.setTimeout(120_000);
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto(`${BASE}/login`);
    await loginViaUi(page, journeyEmail());
    await page.goto(`${BASE}/demo`);
    await page.getByTestId("demo-seed-button").click();
    await page.waitForURL(/\/projects\/[^/]+\/runs\/[^/?]+/, { timeout: 60_000 });
    await page.goto(page.url().split("?")[0] + "?pane=diff");
    await expect(page.getByTestId("run-pane-sheet")).toBeVisible({ timeout: 20_000 });
    await expect(page.locator(".skip-link")).toBeVisible();
  });

  test("public landmarks on RC", async ({ page }) => {
    for (const path of ["/login", "/pricing", "/docs"]) {
      await page.goto(`${BASE}${path}`);
      await expect(page.locator("#main-content")).toBeVisible();
    }
  });
});