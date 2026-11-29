/**
 * E1 — Playwright config for the design-system reference page (/dev/ui).
 *
 * /dev/ui exists only in development builds (production answers 404), so this
 * suite runs against `next dev` and needs no backend stack. It is kept out of
 * the main suite on purpose: specs here end in `.devui.ts`, which neither the
 * main config (`*.e2e.ts`, RC/compose stack) nor vitest picks up.
 *
 *   npx playwright test -c playwright.devui.config.ts --trace off
 *   (PW_CHROMIUM_PATH=/path/to/chrome when the bundled browser is not installed)
 */
import { defineConfig } from "@playwright/test";

const port = Number(process.env.DEVUI_PORT ?? "3200");
const baseURL = process.env.DEVUI_BASE_URL ?? `http://127.0.0.1:${port}`;

export default defineConfig({
  testDir: "./e2e",
  testMatch: /.*\.devui\.ts/,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: false,
  workers: 1,
  reporter: "list",
  // Dark first (D-U2): the boot script follows prefers-color-scheme.
  use: { baseURL, actionTimeout: 10_000, colorScheme: "dark" },
  webServer: process.env.DEVUI_BASE_URL
    ? undefined
    : {
        command: `npx next dev -p ${port}`,
        url: `${baseURL}/dev/ui`,
        reuseExistingServer: true,
        timeout: 180_000,
      },
  projects: [
    {
      name: "chromium",
      use: {
        browserName: "chromium",
        // Set when the machine's Chromium is not the one this Playwright version bundles.
        launchOptions: process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : undefined,
      },
    },
  ],
});
