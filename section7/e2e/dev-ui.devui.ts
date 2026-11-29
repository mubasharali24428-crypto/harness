// E1 exit check — /dev/ui in a real browser: axe clean in both themes, zero
// console errors, no horizontal scroll at 320/375, and the keyboard contract of
// every interactive primitive (the unit tests cover the pure rules; this proves
// the wiring). Run: npx playwright test -c playwright.devui.config.ts --trace off
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const WCAG_TAGS = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"];

async function open(page: Page, errors: string[]) {
  page.on("console", (m) => m.type() === "error" && errors.push(`${m.text()} @ ${m.location().url}`));
  page.on("pageerror", (e) => errors.push(String(e.message)));
  await page.goto("/dev/ui");
  await expect(page.getByRole("heading", { level: 1, name: "Design system" })).toBeVisible();
}

async function axe(page: Page) {
  const r = await new AxeBuilder({ page }).withTags(WCAG_TAGS).analyze();
  return r.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`);
}

test("axe clean in dark and light, no console errors", async ({ page }) => {
  const errors: string[] = [];
  await open(page, errors);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  expect(await axe(page), "dark").toEqual([]);
  await page.getByTestId("theme-toggle").click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(await axe(page), "light").toEqual([]);
  expect(errors).toEqual([]);
});

test("Tabs: arrows move and select, End skips the disabled tab", async ({ page }) => {
  await open(page, []);
  const plan = page.getByRole("tab", { name: "Plan" });
  await plan.focus();
  await page.keyboard.press("ArrowRight");
  await expect(page.getByRole("tab", { name: "Diff" })).toBeFocused();
  await expect(page.getByRole("tab", { name: "Diff" })).toHaveAttribute("aria-selected", "true");
  await expect(page.getByRole("tabpanel")).toHaveText("Diff panel.");
  await page.keyboard.press("End");
  await expect(page.getByRole("tab", { name: "Cost" })).toBeFocused();
  await page.keyboard.press("ArrowRight"); // wraps past the disabled Evidence tab
  await expect(page.getByRole("tab", { name: "Plan" })).toBeFocused();
});

test("DropdownMenu: ↓ opens on the first item, skips disabled, Esc returns focus", async ({ page }) => {
  await open(page, []);
  const trigger = page.getByRole("button", { name: "Actions" });
  await trigger.focus();
  await page.keyboard.press("ArrowDown");
  const menu = page.getByRole("menu", { name: "Run actions" });
  await expect(menu).toBeVisible();
  await expect(trigger).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByRole("menuitem", { name: "Pause" })).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("menuitem", { name: "Checkpoint" })).toBeFocused();
  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("menuitem", { name: "Stop run" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(menu).toBeHidden();
  await expect(trigger).toBeFocused();
  await expect(trigger).toHaveAttribute("aria-expanded", "false");
  // Enter on an item runs it and closes the menu.
  await page.keyboard.press("ArrowUp");
  await expect(page.getByRole("menuitem", { name: "Stop run" })).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(menu).toBeHidden();
  await expect(page.getByRole("status", { name: "Notifications" })).toContainText("Stop — clicked.");
});

test("Popover: opens with focus inside, Esc closes and returns focus", async ({ page }) => {
  await open(page, []);
  const trigger = page.getByRole("button", { name: "Filters" });
  await trigger.click();
  const dialog = page.getByRole("dialog", { name: "Filter runs" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("checkbox", { name: "Needs you" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await expect(trigger).toBeFocused();
});

test("Tooltip: shows on keyboard focus, Esc hides it", async ({ page }) => {
  await open(page, []);
  const trigger = page.getByRole("button", { name: "Hover or focus me" });
  await trigger.focus();
  const tip = page.getByRole("tooltip", { name: "Opens the run in the right pane" });
  await expect(tip).toBeVisible();
  await expect(trigger).toHaveAccessibleDescription("Opens the run in the right pane");
  await page.keyboard.press("Escape");
  await expect(tip).toBeHidden();
});

test("Switch and Checkbox toggle from the keyboard; a locked switch explains itself", async ({ page }) => {
  await open(page, []);
  const weekly = page.getByRole("switch", { name: "Weekly report" });
  await weekly.focus();
  await page.keyboard.press("Space");
  await expect(weekly).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("switch", { name: "Explicit approval (locked)" })).toHaveAttribute(
    "title",
    /Every approval is explicit/,
  );
  const box = page.getByRole("checkbox", { name: "Email me a daily digest" });
  await box.focus();
  await page.keyboard.press("Space");
  await expect(box).toBeChecked();
  await expect(box).toHaveAccessibleDescription("One message a day, never per event.");
});

test("Fields: error and hint are the control's description", async ({ page }) => {
  await open(page, []);
  const email = page.getByRole("textbox", { name: "Email" });
  await expect(email).toHaveAttribute("aria-invalid", "true");
  await expect(email).toHaveAccessibleDescription("Enter an email address, like sam@example.com.");
  await expect(page.getByRole("textbox", { name: "Team name" })).toHaveAccessibleDescription("Shown on invites.");
});

test("Sheet: opens as a modal dialog, Esc closes and focus returns to the opener", async ({ page }) => {
  await open(page, []);
  const opener = page.getByRole("button", { name: "Open right sheet" });
  await opener.click();
  const sheet = page.getByRole("dialog", { name: "Changes" });
  await expect(sheet).toBeVisible();
  await expect(sheet).toHaveAccessibleDescription("3 files changed");
  await page.keyboard.press("Escape");
  await expect(sheet).toBeHidden();
  await expect(opener).toBeFocused();
});

test("Toast: one polite region; errors stay, with Dismiss", async ({ page }) => {
  await open(page, []);
  await page.getByRole("button", { name: "Error toast" }).click();
  const region = page.getByRole("status", { name: "Notifications" });
  await expect(region).toContainText("The run list didn’t load.");
  await region.getByRole("button", { name: "Dismiss" }).click();
  await expect(region).not.toContainText("The run list didn’t load.");
});

for (const width of [320, 375]) {
  test(`no horizontal scroll at ${width} px; the menu stays on screen`, async ({ page }) => {
    await page.setViewportSize({ width, height: 740 });
    await open(page, []);
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
    await page.getByRole("button", { name: "Actions" }).click();
    const box = await page.getByRole("menu", { name: "Run actions" }).boundingBox();
    expect(box).not.toBeNull();
    expect(box!.x).toBeGreaterThanOrEqual(0);
    expect(box!.x + box!.width).toBeLessThanOrEqual(width);
  });
}
