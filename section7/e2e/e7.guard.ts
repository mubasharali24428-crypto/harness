/**
 * E7 guard: multiplayer presence, waits, notifications tie-in, guest portal journey.
 */
import { expect, test, type Browser, type BrowserContext } from "@playwright/test";
import {
  installE7MultiplayerFixture,
  installMocks,
  installNotificationsFixture,
  installPortalGuestFixture,
  installReviewDiffFixture,
  installRunCollabFixture,
  installRunDetailFixture,
  installRunsFixtures,
  installSession,
} from "./guardFixtures";

const RUN = "/projects/p1/runs/run-0001";

async function openRun(browser: Browser, handoffTo?: string) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  await installSession(ctx, "dark");
  const page = await ctx.newPage();
  await installMocks(page);
  await installRunsFixtures(page);
  await installRunDetailFixture(page, { prId: "pr-guard-1" });
  await installReviewDiffFixture(page);
  await installRunCollabFixture(page);
  await installE7MultiplayerFixture(page, "run-0001", { handoffTo });
  await page.goto(RUN);
  await page.waitForSelector(".ws-steps", { timeout: 20_000 });
  return { ctx, page };
}

async function guestContext(ctx: BrowserContext) {
  await ctx.addInitScript(() => {
    const raw = window.localStorage.getItem("harness.session");
    if (!raw) return;
    const s = JSON.parse(raw) as { token: string; principal: Record<string, unknown> };
    s.principal = { ...s.principal, role: "guest" };
    window.localStorage.setItem("harness.session", JSON.stringify(s));
  });
}

test.describe("E7 multiplayer and trust portal", () => {
  test("presence typing and plan approval appear on the run", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    await expect(page.getByTestId("presence-avatars")).toBeVisible();
    await expect(page.getByTestId("presence-typing")).toContainText("typing direction");
    await expect(page.locator("[data-poll-ms='5000']")).toBeVisible();
    await expect(page.getByTestId("run-social-feed")).toContainText("Sara approved the plan");
    await ctx.close();
  });

  test("leader wait block shows for pending approvals", async ({ browser }) => {
    const { ctx, page } = await openRun(browser);
    await expect(page.getByTestId("leader-wait-block")).toContainText("Waiting for Sara");
    await page.getByRole("button", { name: "Remind in Advanced" }).click();
    await expect(page.locator(".ws-pane")).toBeVisible();
    await ctx.close();
  });

  test("handoff wait block shows when a handoff is pending", async ({ browser }) => {
    const { ctx, page } = await openRun(browser, "user-bo");
    await expect(page.getByTestId("handoff-wait-block")).toContainText("user-bo");
    await ctx.close();
  });

  test("guest portal opens a report without write controls", async ({ browser }) => {
    const ctx = await browser.newContext();
    await installSession(ctx, "dark");
    await guestContext(ctx);
    const page = await ctx.newPage();
    await installMocks(page);
    await installPortalGuestFixture(page);
    await installRunsFixtures(page);
    await installRunDetailFixture(page, { prId: "pr-guard-1", settled: true });
    await installReviewDiffFixture(page);
    await installRunCollabFixture(page);
    await page.goto("/portal");
    await expect(page.getByTestId("portal")).toBeVisible();
    await page.locator('[data-testid="portal-project"] a').first().click();
    await expect(page).toHaveURL(/\/report$/);
    await expect(page.getByTestId("run-report")).toBeVisible();
    await expect(page.locator("#ws-composer-input")).toHaveCount(0);
    await expect(page.getByTestId("review-approve")).toHaveCount(0);
    await ctx.close();
  });

  test("guest cannot open a run outside the granted project", async ({ browser }) => {
    const ctx = await browser.newContext();
    await installSession(ctx, "dark");
    await guestContext(ctx);
    const page = await ctx.newPage();
    await installMocks(page);
    await installPortalGuestFixture(page);
    await installRunDetailFixture(page);
    await page.goto("/projects/p2/runs/run-other/report");
    await expect(page.getByText("Run not found")).toBeVisible();
    await ctx.close();
  });

  test("notifications inbox and home Needs-you link", async ({ browser }) => {
    const ctx = await browser.newContext();
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installRunsFixtures(page);
    await installNotificationsFixture(page);
    await page.goto("/");
    await expect(page.getByTestId("needs-you-inbox")).toContainText("Notifications");
    await page.goto("/notifications");
    await expect(page.getByTestId("inbox")).toBeVisible();
    await expect(page.getByTestId("notification-n1")).toBeVisible();
    await ctx.close();
  });
});