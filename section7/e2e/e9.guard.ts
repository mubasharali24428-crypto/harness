/**
 * E9 guard: cost, meeting, docs, notifications, tree, checkpoints — primary
 * surfaces on the local build with mocked APIs.
 */
import { expect, test, type Browser } from "@playwright/test";
import {
  installE9HouseFixtures,
  installMocks,
  installNotificationsFixture,
  installRunsFixtures,
  installSessionWithProject,
  installTreeFixture,
  overflow,
} from "./guardFixtures";

async function openShell(browser: Browser) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSessionWithProject(ctx, "dark");
  const page = await ctx.newPage();
  await installMocks(page);
  await installRunsFixtures(page);
  await installE9HouseFixtures(page);
  return { ctx, page };
}

test.describe("E9 the rest of the house", () => {
  test("cost dashboard shows headline, by-day chart, and export", async ({ browser }) => {
    const { ctx, page } = await openShell(browser);
    await page.goto("/dashboard/cost");
    await expect(page.getByTestId("cost-headline")).toContainText("$4.56");
    await expect(page.getByRole("img", { name: /Daily spend/i })).toBeVisible();
    await expect(page.getByTestId("export-csv")).toBeEnabled();
    await expect(page.getByText("stub-fast")).toBeVisible();
    await expect(page.getByTestId("cost-by-run")).toContainText("run-0001");
    await ctx.close();
  });

  test("docs entry page is reachable with honest quickstart copy", async ({ browser }) => {
    const { ctx, page } = await openShell(browser);
    await page.goto("/docs");
    await expect(page.getByTestId("docs-home")).toContainText("Documentation");
    await expect(page.getByText("Start the stack")).toBeVisible();
    await ctx.close();
  });

  test("notifications inbox lists items", async ({ browser }) => {
    const { ctx, page } = await openShell(browser);
    await installNotificationsFixture(page);
    await page.goto("/notifications");
    await expect(page.getByTestId("inbox")).toBeVisible();
    await expect(page.getByTestId("notification-n1")).toBeVisible();
    await ctx.close();
  });

  test("project tree loads the repo browser", async ({ browser }) => {
    const { ctx, page } = await openShell(browser);
    await installTreeFixture(page);
    await page.goto("/projects/p1/tree");
    await expect(page.getByTestId("repo-tree")).toBeVisible();
    await expect(page.getByText("retry.py")).toBeVisible();
    await ctx.close();
  });

  test("checkpoints page lists snapshots", async ({ browser }) => {
    const { ctx, page } = await openShell(browser);
    await page.goto("/projects/p1/runs/run-0001/checkpoints");
    await expect(page.getByTestId("checkpoints-page")).toBeVisible();
    await expect(page.getByTestId("checkpoints-panel")).toContainText("abc1234");
    await ctx.close();
  });

  test("meeting area shows the start control when idle", async ({ browser }) => {
    const { ctx, page } = await openShell(browser);
    await page.goto("/meeting");
    await expect(page.getByRole("heading", { name: /Meeting Area/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /Start a live meeting/i })).toBeVisible();
    await ctx.close();
  });

  test("house routes avoid horizontal scroll at 375", async ({ browser }) => {
    const routes = [
      "/dashboard/cost",
      "/docs",
      "/notifications",
      "/meeting",
      "/projects/p1/tree",
      "/projects/p1/runs/run-0001/checkpoints",
    ];
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    await installSessionWithProject(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await installE9HouseFixtures(page);
    await installNotificationsFixture(page);
    await installTreeFixture(page);
    const bad: string[] = [];
    for (const route of routes) {
      await page.goto(route);
      await page.waitForTimeout(400);
      const px = await overflow(page);
      if (px > 0) bad.push(`${route} +${px}px`);
    }
    await ctx.close();
    expect(bad, bad.join("\n")).toEqual([]);
  });
});