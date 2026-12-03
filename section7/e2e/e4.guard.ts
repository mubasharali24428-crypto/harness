/**
 * E4 guard: the composer as the single input — slash menu, @path mention,
 * per-run draft, and input history, all keyboard-only. Local build, mocked APIs.
 */
import { expect, test, type Browser } from "@playwright/test";
import { installMocks, installRunDetailFixture, installRunsFixtures, installSession, installTreeFixture } from "./guardFixtures";

const RUN = "/projects/p1/runs/run-0001";

async function openRun(browser: Browser) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSession(ctx, "dark");
  const page = await ctx.newPage();
  page.on("pageerror", (err) => console.log("[e4] pageerror " + String(err) + "\n" + (err as Error).stack));
  page.on("console", (m) => { if (m.type() === "error") console.log("[e4] console " + m.text()); });
  await installMocks(page);
  await installRunsFixtures(page);
  await installRunDetailFixture(page);
  await installTreeFixture(page);
  await page.goto(RUN);
  await page.waitForSelector("#ws-composer-input", { timeout: 20_000 });
  return { ctx, page };
}

test.describe("E4 composer power", () => {
  test("the slash menu filters and a command runs from the keyboard", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const input = page.locator("#ws-composer-input");
    await input.focus();
    await page.keyboard.type("/he");
    await expect(page.getByTestId("slash-menu")).toBeVisible();
    await expect(page.locator('[data-command="help"]')).toBeVisible();
    await page.keyboard.press("Enter");
    await expect(input).toHaveValue("/help ");
    await page.keyboard.press("Enter");
    await expect(page.locator(".ws-composer-note")).toContainText("Commands:");
    await expect(page.locator(".ws-composer-note")).toContainText("/pause");
    await ctx.close();
  });

  test("typing @ opens file suggestions and Enter inserts the path", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const input = page.locator("#ws-composer-input");
    await input.focus();
    await page.keyboard.type("please look at @ret");
    await expect(page.getByTestId("mention-menu")).toBeVisible();
    await expect(page.locator('[data-path="retry.py"]')).toBeVisible();
    await page.keyboard.press("Enter");
    await expect(input).toHaveValue("please look at @retry.py ");
    await ctx.close();
  });

  test("the draft survives a reload for the same run", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const input = page.locator("#ws-composer-input");
    await input.focus();
    await page.keyboard.type("keep this thought");
    await page.waitForTimeout(150);
    await page.reload();
    await page.waitForSelector("#ws-composer-input", { timeout: 20_000 });
    await expect(page.locator("#ws-composer-input")).toHaveValue("keep this thought");
    await ctx.close();
  });

  test("ArrowUp in an empty composer recalls the last input", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    const input = page.locator("#ws-composer-input");
    await input.focus();
    await page.keyboard.type("/help");
    await page.keyboard.press("Enter");
    await expect(page.locator(".ws-composer-note")).toContainText("Commands:");
    await expect(input).toHaveValue("");
    await page.keyboard.press("ArrowUp");
    await expect(input).toHaveValue("/help");
    await ctx.close();
  });
});
