/**
 * G2 guard cases (ui-e1-verified-next-batch-2026-11-29.md):
 * zero hydration errors, stored light theme, CLS <= 0.05, no sideways
 * scroll at 375, axe clean. Run on E1 tip and on f22a108.
 */
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import {
  ROUTES, SETTINGS_ROUTES, installCls, installMocks, installSession,
  overflow, readCls, watchHydration,
} from "./guardFixtures";

test.describe("G2 UI guard", () => {
  for (const theme of ["dark", "light"] as const) {
    test("no hydration errors on all " + ROUTES.length + " static routes (" + theme + ")", async ({ browser }) => {
      const ctx = await browser.newContext({ colorScheme: theme });
      await installSession(ctx, theme);
      const page = await ctx.newPage();
      await installMocks(page);
      const errors = watchHydration(page);
      const bad: string[] = [];
      for (const route of ROUTES) {
        errors.length = 0;
        await page.goto(route);
        await page.waitForLoadState("domcontentloaded");
        await page.waitForTimeout(500);
        if (errors.length) bad.push(route + ": " + errors.join(" | "));
      }
      await ctx.close();
      expect(bad, bad.join("\n")).toEqual([]);
    });
  }

  test("stored light theme survives /settings/account", async ({ browser }) => {
    const ctx = await browser.newContext();
    await installSession(ctx, "light");
    const page = await ctx.newPage();
    await installMocks(page);
    await page.goto("/settings/account");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await ctx.close();
  });

  test("CLS <= 0.05 on every settings route at 375 and 1440", async ({ browser }) => {
    const ctx = await browser.newContext();
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    await installCls(page);
    const bad: string[] = [];
    for (const width of [375, 1440]) {
      await page.setViewportSize({ width, height: width === 375 ? 812 : 900 });
      for (const route of SETTINGS_ROUTES) {
        await page.goto(route);
        await page.waitForTimeout(800);
        const cls = await readCls(page);
        console.log("[g2] CLS " + route + " " + width + " = " + cls.toFixed(4));
        if (cls > 0.05) bad.push(route + " " + width + " CLS " + cls.toFixed(4));
      }
    }
    await ctx.close();
    expect(bad, bad.join("\n")).toEqual([]);
  });

  test("no horizontal page scroll at 375", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    await installSession(ctx, "dark");
    const page = await ctx.newPage();
    await installMocks(page);
    const bad: string[] = [];
    for (const route of ROUTES) {
      await page.goto(route);
      await page.waitForTimeout(500);
      const px = await overflow(page);
      if (px > 0) {
        const widest = await page.evaluate(() => [...document.querySelectorAll("*")]
          .filter((el) => el.getBoundingClientRect().right > window.innerWidth + 1)
          .slice(0, 5)
          .map((el) => el.tagName + "." + String(el.className).slice(0, 80)));
        console.log("[g2] overflow " + route + " " + px + "px " + JSON.stringify(widest));
        bad.push(route + " " + px + "px");
      }
    }
    await ctx.close();
    expect(bad, bad.join("\n")).toEqual([]);
  });

  test("axe clean on all routes in both themes", async ({ browser }) => {
    const bad: string[] = [];
    for (const theme of ["dark", "light"] as const) {
      const ctx = await browser.newContext();
      await installSession(ctx, theme);
      const page = await ctx.newPage();
      await installMocks(page);
      const jsErrors: string[] = [];
      page.on("pageerror", (e) => jsErrors.push(String(e)));
      for (const route of ROUTES) {
        jsErrors.length = 0;
        await page.goto(route);
        await page.waitForTimeout(500);
        const axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
        if (axe.violations.length) {
          console.log("[g2] axe " + route + " " + theme + " url=" + page.url() + " title=" + JSON.stringify(await page.title()) + " js=" + JSON.stringify(jsErrors.slice(0, 2)));
          for (const v of axe.violations) console.log("[g2]    " + v.id + " " + JSON.stringify(v.nodes.slice(0, 2).map((n) => n.html.slice(0, 180))));
          bad.push(route + " " + theme + ": " + axe.violations.map((v) => v.id).join(","));
        }
      }
      await ctx.close();
    }
    expect(bad, bad.join("\n")).toEqual([]);
  });
});
