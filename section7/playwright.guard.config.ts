/**
 * G2 — committed guard suite. Runs on a local production build with mocked
 * APIs (no stack, no paid run, no deploy). Specs end in .guard.ts so neither
 * the main *.e2e.ts config nor vitest picks them up.
 *
 *   cd section7 && npm run build && npx playwright test -c playwright.guard.config.ts --trace off
 */
import { defineConfig } from "@playwright/test";

const port = Number(process.env.G2_PORT ?? "3201");
const baseURL = process.env.G2_BASE_URL ?? "http://127.0.0.1:" + port;

export default defineConfig({
  testDir: "./e2e",
  testMatch: /.*\.guard\.ts/,
  timeout: 120_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: "list",
  webServer: process.env.G2_BASE_URL
    ? undefined
    : {
        command: "npm run build && npx next start -p " + port,
        url: baseURL + "/login",
        reuseExistingServer: true,
        timeout: 300_000,
      },
  use: { baseURL, trace: "off", actionTimeout: 15_000, navigationTimeout: 30_000 },
  projects: [
    {
      name: "chromium",
      use: {
        browserName: "chromium",
        launchOptions: process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : undefined,
      },
    },
  ],
});
