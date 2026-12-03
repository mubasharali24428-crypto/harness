/**
 * E2 shell guard: search, j/k, ⌘B, palette recents, CLS on /runs and INP on
 * the shell controls. Local production build, mocked APIs, no paid run.
 */
import { expect, test, type Browser } from "@playwright/test";
import { installCls, installMocks, installRunsFixtures, installSession, readCls } from "./guardFixtures";

async function open(browser: Browser, path = "/runs") {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSession(ctx, "dark");
  const page = await ctx.newPage();
  await installMocks(page);
  await installRunsFixtures(page);
  await page.goto(path);
  await page.waitForSelector(".ws-row", { timeout: 20_000 });
  return { ctx, page };
}

test.describe("E2 shell, navigation and speed", () => {
  test("search is local to loaded runs and j/k moves focus through rows", async ({ browser }) => {
    const { ctx, page } = await open(browser);
    const search = page.getByLabel("Search loaded runs");
    await search.fill("login");
    await expect(page.locator(".ws-row")).toHaveCount(1);
    await expect(page.locator(".ws-row")).toContainText("Fix the login bug");
    await search.fill("nothing matches this");
    await expect(page.getByText(/Searched 10 loaded runs/)).toBeVisible();
    await search.fill("");
    await expect(page.locator(".ws-row")).toHaveCount(10);
    await page.locator(".ws-row").first().focus();
    await page.keyboard.press("j");
    await expect(page.locator(".ws-row").nth(1)).toBeFocused();
    await page.keyboard.press("k");
    await expect(page.locator(".ws-row").first()).toBeFocused();
    await ctx.close();
  });

  test("Command-B collapses and restores the sidebar", async ({ browser }) => {
    const { ctx, page } = await open(browser);
    await page.keyboard.press("Meta+b");
    await expect(page.locator(".shell")).toHaveClass(/shell-collapsed/);
    const width = (await page.locator(".sidebar").boundingBox())?.width ?? 0;
    expect(width).toBeLessThan(70);
    await page.keyboard.press("Meta+b");
    await expect(page.locator(".shell")).not.toHaveClass(/shell-collapsed/);
    await ctx.close();
  });

  test("a palette choice is remembered as a recent item", async ({ browser }) => {
    const { ctx, page } = await open(browser);
    await page.keyboard.press("Meta+k");
    await expect(page.getByPlaceholder("Where to?")).toBeVisible();
    await page.getByPlaceholder("Where to?").fill("All runs");
    await page.keyboard.press("Enter");
    await expect.poll(() => page.evaluate(() => window.localStorage.getItem("harness.paletteRecent")))
      .toContain("runs");
    await page.keyboard.press("Meta+k");
    const ids = await page.locator("[data-entry]").evaluateAll((els) => els.map((e) => e.getAttribute("data-entry")));
    expect(ids[0]).toBe("runs"); // the recent group is first
    await ctx.close();
  });

  test("CLS on /runs stays under 0.05 at 375 and 1440", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await installCls(page);
    await page.goto("/runs");
    await page.waitForSelector(".ws-row", { timeout: 20_000 });
    for (const width of [1440, 375]) {
      await page.setViewportSize({ width, height: 900 });
      await page.waitForTimeout(800);
      const cls = await readCls(page);
      const sources = await page.evaluate(() => (window as unknown as { __clsSources: unknown[] }).__clsSources);
      console.log("[e2] CLS /runs " + width + " = " + cls.toFixed(4) + " sources=" + JSON.stringify(sources).slice(0, 1600));
      expect(cls).toBeLessThanOrEqual(0.05);
    }
    await ctx.close();
  });

  test("right-pane width is remembered per viewer", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await page.goto("/projects/p1/runs/run-0001?pane=diff");
    const resizer = page.locator(".ws-pane-resizer");
    await resizer.waitFor({ timeout: 20_000 });
    await resizer.focus();
    await page.keyboard.press("ArrowLeft");
    await page.keyboard.press("ArrowLeft");
    const width = await page.locator(".ws-run").evaluate((el) =>
      getComputedStyle(el).getPropertyValue("--pane-width").trim());
    expect(width).toBe("420px");
    await expect.poll(() => page.evaluate(() => window.localStorage.getItem("harness.paneWidth"))).toBe("420");
    await page.reload();
    await resizer.waitFor({ timeout: 20_000 });
    expect(await page.locator(".ws-run").evaluate((el) =>
      getComputedStyle(el).getPropertyValue("--pane-width").trim())).toBe("420px");
    await ctx.close();
  });

  test("interaction latency on sidebar and palette stays under 200 ms", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await page.addInitScript(() => {
      (window as unknown as { __inps: number[] }).__inps = [];
      new PerformanceObserver((list) => {
        for (const e of list.getEntries()) {
          const d = (e as PerformanceEntry & { duration: number }).duration;
          if (d > 0) (window as unknown as { __inps: number[] }).__inps.push(d);
        }
      }).observe({ type: "event", buffered: true, durationThreshold: 0 } as unknown as PerformanceObserverInit);
    });
    await page.goto("/runs");
    await page.waitForSelector(".ws-row", { timeout: 20_000 });
    await page.getByLabel("Search loaded runs").fill("login");
    await page.locator(".ws-row").first().focus();
    await page.keyboard.press("j");
    await page.keyboard.press("Meta+k");
    await page.getByPlaceholder("Where to?").fill("cost");
    await page.keyboard.press("Escape");
    await page.waitForTimeout(300);
    const inps = await page.evaluate(() => (window as unknown as { __inps: number[] }).__inps);
    const worst = inps.length ? Math.max(...inps) : 0;
    console.log("[e2] INP samples=" + inps.length + " worst=" + worst.toFixed(1) + " ms");
    expect(worst).toBeLessThanOrEqual(200);
    await ctx.close();
  });
});
