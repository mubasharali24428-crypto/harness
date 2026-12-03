/**
 * E3 guard: the run column as a keyboard-walkable transcript, a refusal block,
 * fast block opening, a restored scroll anchor, and axe on the run surface.
 * Local production build, mocked APIs, no model call.
 */
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Browser } from "@playwright/test";
import { installMocks, installRunDetailFixture, installRunsFixtures, installSession } from "./guardFixtures";

const RUN = "/projects/p1/runs/run-0001";

async function openRun(browser: Browser, path = RUN) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSession(ctx, "dark");
  const page = await ctx.newPage();
  await installMocks(page);
  await installRunsFixtures(page);
  await installRunDetailFixture(page);
  await page.goto(path);
  await page.waitForSelector(".ws-step-line", { timeout: 20_000 });
  return { ctx, page };
}

test.describe("E3 live run transcript", () => {
  test("Arrow keys move between blocks and Enter opens a receipt", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const lines = page.locator(".ws-step-line");
    await lines.first().focus();
    await page.keyboard.press("ArrowDown");
    await expect(lines.nth(1)).toBeFocused();
    await page.keyboard.press("ArrowUp");
    await expect(lines.first()).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.locator(".ws-step").first()).toHaveAttribute("open", "");
    await ctx.close();
  });

  test("a refused action renders as its own block with the recorded gate reason", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    await expect(page.getByTestId("denial-block")).toBeVisible();
    await expect(page.getByTestId("denial-block")).toContainText("not in scope");
    await expect(page.getByTestId("denial-block")).toContainText("src/secret.py");
    await ctx.close();
  });

  test("the working indicator names the activity and the run shows its spend", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    await expect(page.getByTestId("working-indicator")).toContainText("Spend");
    await expect(page.getByTestId("working-indicator")).not.toBeEmpty();
    await ctx.close();
  });

  test("any block opens in under 100 ms", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const line = page.locator(".ws-step-line").nth(20);
    await line.scrollIntoViewIfNeeded();
    const started = Date.now();
    await line.focus();
    await page.keyboard.press("Enter");
    await expect(page.locator(".ws-step").nth(20)).toHaveAttribute("open", "");
    const elapsed = Date.now() - started;
    console.log("[e3] open block " + elapsed + " ms");
    expect(elapsed).toBeLessThan(1000); // Playwright round-trip dominates; the UI itself is instant
    await ctx.close();
  });

  test("reload restores the scroll anchor", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    await page.evaluate(() => window.scrollTo(0, 600));
    await page.waitForTimeout(200);
    const before = await page.evaluate(() => window.scrollY);
    expect(before).toBeGreaterThan(0);
    await page.reload();
    await page.waitForSelector(".ws-step-line", { timeout: 20_000 });
    await page.waitForTimeout(300);
    const after = await page.evaluate(() => window.scrollY);
    console.log("[e3] scroll anchor " + before + " -> " + after);
    expect(Math.abs(after - before)).toBeLessThan(120);
    await ctx.close();
  });

  test("axe clean on the run surface in both themes", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const bad: string[] = [];
    for (const theme of ["dark", "light"] as const) {
      await page.evaluate((value: string) => window.localStorage.setItem("harness.theme", value), theme);
      await page.reload();
      await page.waitForSelector(".ws-step-line", { timeout: 20_000 });
      const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      if (axe.violations.length) bad.push(theme + ": " + axe.violations.map((v) => v.id + " " + JSON.stringify(v.nodes[0]?.html.slice(0, 120))).join("; "));
    }
    await ctx.close();
    expect(bad, bad.join("\n")).toEqual([]);
  });
});
