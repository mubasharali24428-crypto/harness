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
  // RC closure renders the pane twice (desktop aside + phone sheet); target the visible one.
  const region = page.locator('[data-testid="preview-diff"]:visible').first();
  await region.waitFor({ timeout: 20_000 });
  return { ctx, page, region };
}

test.describe("E5 review diff", () => {
  test("the file tree responds to j and r", async ({ browser }) => {
    const { ctx, page, region } = await openDiff(browser);
    await region.focus();
    const before = await region.locator(".ws-diff-file-btn.active code").innerText();
    await page.keyboard.press("j");
    const after = await region.locator(".ws-diff-file-btn.active code").innerText();
    expect(after).not.toBe(before);
    await page.keyboard.press("r");
    await expect(region.getByTestId("diff-reviewed-count")).toContainText("1 of");
    await ctx.close();
  });

  test("CodeMirror shows syntax-toned diff on the active file", async ({ browser }) => {
    const { ctx, region } = await openDiff(browser);
    await expect(region.getByTestId("diff-codemirror")).toBeVisible();
    await ctx.close();
  });

  test("split layout and n/p hunk focus", async ({ browser }) => {
    const { ctx, page, region } = await openDiff(browser);
    await region.focus();
    await region.getByRole("button", { name: "Split" }).click();
    await expect(region.getByTestId("diff-split-view")).toBeVisible();
    const hunk = region.getByTestId("active-hunk");
    const first = await hunk.innerText();
    await page.keyboard.press("n");
    await expect(hunk).not.toHaveText(first);
    await ctx.close();
  });
});