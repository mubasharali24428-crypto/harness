/**
 * Part 56 regressions found by the all-route browser/axe walk (2026-11-30).
 * Each assertion below failed on the pre-fix tree; see
 * docs/briefs/evidence/s14-2026-11-30/part56.md for the mutation checks.
 */
import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { journeyEmail, loginViaUi } from "./support";

const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"];

test.describe("Part 56 regression pins", () => {
  test("documentation code blocks are keyboard-focusable at phone width", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.goto("/docs");
    const pres = page.locator("pre");
    expect(await pres.count(), "the four command blocks are on the page").toBe(4);
    for (let i = 0; i < 4; i += 1) {
      await expect(pres.nth(i)).toHaveAttribute("tabindex", "0");
    }
  });

  test("a red pill meets 4.5:1 in the light theme", async ({ page }) => {
    await loginViaUi(page, journeyEmail());
    await page.goto("/settings/billing");
    await page.evaluate(() => {
      const pill = document.createElement("span");
      pill.className = "pill red";
      pill.textContent = "Action needed";
      document.body.append(pill);
    });
    const results = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
    expect(results.violations.filter((v) => v.id === "color-contrast").map((v) => v.nodes.length))
      .toEqual([]);
  });

  test("the integrations form does not widen the page at 320 px", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await loginViaUi(page, journeyEmail());
    await page.goto("/settings/integrations");
    await page.waitForLoadState("networkidle");
    const size = await page.evaluate(() => ({
      inner: window.innerWidth,
      scroll: document.documentElement.scrollWidth,
    }));
    expect(size.scroll, `page scrolls sideways (${size.scroll} > ${size.inner})`).toBeLessThanOrEqual(size.inner + 1);
  });

  test("meeting cards do not widen the page at 320 px", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await loginViaUi(page, journeyEmail());
    await page.goto("/meeting");
    await page.waitForLoadState("networkidle");
    const size = await page.evaluate(() => ({
      inner: window.innerWidth,
      scroll: document.documentElement.scrollWidth,
    }));
    expect(size.scroll, `page scrolls sideways (${size.scroll} > ${size.inner})`).toBeLessThanOrEqual(size.inner + 1);
  });
});
