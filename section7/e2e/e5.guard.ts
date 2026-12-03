/**
 * E5 guard: diff file tree, j/k between files, r mark reviewed, CodeMirror tone.
 */
import { expect, test, type Browser } from "@playwright/test";
import {
  installMocks,
  installReviewDiffFixture,
  installRunCollabFixture,
  installRunDetailFixture,
  installRunsFixtures,
  installSession,
} from "./guardFixtures";

const RUN = "/projects/p1/runs/run-0001";
const PR_ID = "pr-guard-1";

async function openDiff(browser: Browser) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSession(ctx, "dark");
  const page = await ctx.newPage();
  page.on("pageerror", (err) => console.log("[e5] pageerror " + String(err)));
  await installMocks(page);
  await installRunsFixtures(page);
  await installRunDetailFixture(page, { prId: PR_ID });
  await installReviewDiffFixture(page, PR_ID);
  await installRunCollabFixture(page);
  await page.goto(`${RUN}?pane=diff`);
  await page.waitForSelector('[data-testid="preview-diff"]', { timeout: 20_000 });
  return { ctx, page };
}

test.describe("E5 review diff", () => {
  test("the file tree responds to j and r", async ({ browser }) => {
    const { ctx, page } = await openDiff(browser);
    const region = page.getByTestId("preview-diff");
    await region.focus();
    const before = await page.locator(".ws-diff-file-btn.active code").innerText();
    await page.keyboard.press("j");
    const after = await page.locator(".ws-diff-file-btn.active code").innerText();
    expect(after).not.toBe(before);
    await page.keyboard.press("r");
    await expect(page.getByTestId("diff-reviewed-count")).toContainText("1 of");
    await ctx.close();
  });

  test("CodeMirror shows syntax-toned diff on the active file", async ({ browser }) => {
    const { ctx, page } = await openDiff(browser);
    await expect(page.getByTestId("diff-codemirror")).toBeVisible();
    await ctx.close();
  });

  test("split layout and n/p hunk focus", async ({ browser }) => {
    const { ctx, page } = await openDiff(browser);
    const region = page.getByTestId("preview-diff");
    await region.focus();
    await region.getByRole("button", { name: "Split" }).click();
    await expect(page.getByTestId("diff-split-view")).toBeVisible();
    const hunk = page.getByTestId("active-hunk");
    const first = await hunk.innerText();
    await page.keyboard.press("n");
    await expect(hunk).not.toHaveText(first);
    await ctx.close();
  });
});