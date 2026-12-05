// browser-check.mjs: real-browser responsive, keyboard and automated-accessibility check (parts 12 and 56).
//
// Drives the running Next.js app in Chromium at five viewport widths and reports, per route and width:
//   * horizontal page overflow (WCAG 1.4.10 reflow at 320/640 px = 400%/200% zoom at 1280),
//   * the keyboard walk: skip link first and working, every tab stop has an accessible name and a visible focus
//     indicator (pixel comparison, not computed style), no keyboard trap, the skip link moves focus into <main>,
//   * an axe scan with the same WCAG 2.2 A/AA tags as e2e/a11y.e2e.ts,
//   * interactive elements smaller than 24 x 24 CSS px (WCAG 2.5.8; informational).
//
// The app runs against the compose backends; the run routes use the demo seed. The data is synthetic
// (a replayed run and a throwaway login), never real user data. This is a layout/keyboard/axe check,
// not a screen-reader or visual-regression check.
//
//   cd section7 && npx next dev -p 3000 &     # or a built compose frontend
//   BASE_URL=http://localhost:3000 node scripts/browser-check.mjs [--json out.json]
//
// Env: BASE_URL (default http://localhost:3000), PW_CHROMIUM (path to a chromium binary).
// Exit code: 0 when every hard check passes, 1 otherwise.
import { createRequire } from "node:module";
import { readFileSync, writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const BASE = (process.env.BASE_URL ?? "http://localhost:3000").replace(/\/$/, "");
const require = createRequire(import.meta.url);
const jsonOut = process.argv.includes("--json") ? process.argv[process.argv.indexOf("--json") + 1] : null;

const VIEWPORTS = [
  { name: "320x640", width: 320, height: 640 },
  { name: "375x667", width: 375, height: 667 },
  { name: "640x800", width: 640, height: 800 }, // 1280 px at 200% zoom
  { name: "768x1024", width: 768, height: 1024 },
  { name: "1280x800", width: 1280, height: 800 },
];
const MAX_TABS = 400;

function axeSource() {
  try {
    return readFileSync(process.env.AXE_PATH ?? require.resolve("axe-core/axe.min.js"), "utf8");
  } catch {
    return null;
  }
}

// Every page.tsx under app/, in path order. Dynamic routes get their ids from the demo seed.
// `expectSkipLink` follows AppShell (the skip link lives there); pages with a single control or
// no interactive content have no bypass blocks to skip, so no skip link is asserted there.
const PAGES = [
  { name: "auth/sso/callback", path: "/auth/sso/callback", expectSkipLink: false },
  { name: "dashboard/cost", path: "/dashboard/cost", expectSkipLink: true },
  { name: "demo", path: "/demo", expectSkipLink: false },
  { name: "docs", path: "/docs", expectSkipLink: false },
  { name: "login", path: "/login", expectSkipLink: false },
  { name: "meeting", path: "/meeting", expectSkipLink: true },
  { name: "notifications", path: "/notifications", expectSkipLink: true },
  { name: "notifications/unsubscribe", path: "/notifications/unsubscribe", expectSkipLink: false, allowNoStops: true },
  { name: "onboarding", path: "/onboarding", expectSkipLink: true },
  { name: "root (/)", path: "/", expectSkipLink: true },
  { name: "portal", path: "/portal", expectSkipLink: false },
  { name: "pricing", path: "/pricing", expectSkipLink: false },
  { name: "projects/[projectId]/planning", path: "DYNAMIC:planning", expectSkipLink: true },
  { name: "projects/[projectId]/runs/[runId]/checkpoints", path: "DYNAMIC:checkpoints", expectSkipLink: true },
  { name: "run (shared run page)", path: "DYNAMIC:run", expectSkipLink: true, expectTerminal: true, action: true },
  { name: "projects/[projectId]/runs/[runId]/report", path: "DYNAMIC:report", expectSkipLink: false, allowNoStops: true },
  { name: "projects/[projectId]/tree", path: "DYNAMIC:tree", expectSkipLink: true },
  { name: "review", path: "/review", expectSkipLink: true },
  { name: "runs", path: "/runs", expectSkipLink: true },
  { name: "settings/account", path: "/settings/account", expectSkipLink: true },
  { name: "settings/billing", path: "/settings/billing", expectSkipLink: true },
  { name: "settings/governance", path: "/settings/governance", expectSkipLink: true },
  { name: "settings/integrations", path: "/settings/integrations", expectSkipLink: true },
  { name: "settings/keys", path: "/settings/keys", expectSkipLink: true },
  { name: "settings/models", path: "/settings/models", expectSkipLink: true },
  { name: "settings/notifications", path: "/settings/notifications", expectSkipLink: true },
  { name: "settings/page", path: "/settings", expectSkipLink: true },
  { name: "settings/project", path: "/settings/project", expectSkipLink: true },
  { name: "settings/team", path: "/settings/team", expectSkipLink: true },
  { name: "triage", path: "/triage", expectSkipLink: true },
];

const NAME_FN = () => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const text = (n) => (n?.textContent ?? "").replace(/\s+/g, " ").trim();
  const labelledby = (el.getAttribute("aria-labelledby") ?? "").split(/\s+/).filter(Boolean).map((id) => text(document.getElementById(id))).join(" ");
  const labels = el.labels ? [...el.labels].map(text).join(" ") : "";
  const name = el.getAttribute("aria-label") || labelledby || labels || text(el) || el.getAttribute("alt") || el.getAttribute("title")
    || el.getAttribute("placeholder") || (el.tagName === "INPUT" && ["button", "submit"].includes(el.type) ? el.value : "") || "";
  const r = el.getBoundingClientRect();
  const label = `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ""}${el.getAttribute("role") ? `[role=${el.getAttribute("role")}]` : ""}`;
  return { label, name: name.trim(), x: r.x, y: r.y, w: r.width, h: r.height, tabindex: el.getAttribute("tabindex"), inMain: !!el.closest("main,[role=main]") };
};

async function focusIndicatorVisible(page, box) {
  const pad = 6;
  const vp = page.viewportSize();
  const x = Math.max(0, Math.floor(box.x - pad)), y = Math.max(0, Math.floor(box.y - pad));
  const w = Math.min(vp.width - x, Math.ceil(box.w + pad * 2)), h = Math.min(vp.height - y, Math.ceil(box.h + pad * 2));
  if (w <= 0 || h <= 0 || box.y + box.h < 0 || box.y > vp.height) return null; // off screen: cannot judge
  const clip = { x, y, width: w, height: h };
  const focused = await page.screenshot({ clip });
  await page.evaluate(() => { window.__prevFocus = document.activeElement; document.activeElement.blur(); });
  const blurred = await page.screenshot({ clip });
  await page.evaluate(() => { window.__prevFocus?.focus(); });
  return !focused.equals(blurred);
}

async function overflow(page) {
  return page.evaluate(() => {
    const w = window.innerWidth;
    const sw = document.documentElement.scrollWidth;
    const clipped = (e) => {
      for (let a = e.parentElement; a && a !== document.documentElement; a = a.parentElement) {
        const o = getComputedStyle(a).overflowX;
        if (o === "auto" || o === "scroll" || o === "hidden" || o === "clip") return true;
      }
      return false;
    };
    const wide = sw > w + 1
      ? [...document.querySelectorAll("body *")].filter((e) => !clipped(e) && !e.closest("table") && e.getBoundingClientRect().right > w + 1)
          .sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right)
          .slice(0, 6).map((e) => `${e.tagName.toLowerCase()}${e.id ? `#${e.id}` : ""}${e.getAttribute("aria-label") ? `[${e.getAttribute("aria-label")}]` : ""} right=${Math.round(e.getBoundingClientRect().right)}`)
      : [];
    // WCAG 1.4.10 explicitly permits two-dimensional scrolling for data tables.
    const tableOnly = wide.length === 0 && sw > w + 1;
    return { innerWidth: w, scrollWidth: sw, overflowing: wide.length > 0, tableOnly, wide };
  });
}

async function keyboardWalk(page, { expectSkipLink }) {
  const out = { stops: 0, unnamed: [], noIndicator: [], notJudged: 0, skipLink: null, trap: false, cycled: false, sample: [] };
  await page.evaluate(() => {
    if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
    window.scrollTo(0, 0);
  });
  const seen = new Set();
  let prev = null, same = 0;
  for (let i = 0; i < MAX_TABS; i += 1) {
    await page.keyboard.press("Tab");
    const info = await page.evaluate(NAME_FN);
    if (!info) { out.cycled = true; break; }
    const key = `${info.label}|${info.name}|${Math.round(info.x)}|${Math.round(info.y)}`;
    if (i === 0) {
      out.skipLink = { label: info.label, name: info.name };
      const vis0 = await focusIndicatorVisible(page, info);
      if (vis0 === null) out.notJudged += 1; else if (!vis0) out.noIndicator.push(`${info.label} "${info.name.slice(0, 30)}"`);
      if (!info.name) out.unnamed.push(info.label);
      out.stops += 1;
      seen.add(key);
      if (out.sample.length < 6) out.sample.push(`${info.label} "${info.name.slice(0, 40)}"`);
      if (expectSkipLink && /skip/i.test(info.name)) {
        await page.keyboard.press("Enter");
        const landed = await page.evaluate(() => {
          const a = document.activeElement;
          return { tag: a?.tagName?.toLowerCase(), id: a?.id ?? "", inMain: !!a?.closest?.("main,[role=main]"), hash: location.hash };
        });
        out.skipLink.landed = landed;
        await page.keyboard.press("Tab");
        const after = await page.evaluate(NAME_FN);
        // Focus left the document: no further stop exists. Landing inside <main> still passes.
        out.skipLink.nextStopInMain = after ? !!after.inMain : !!landed.inMain;
        if (after) {
          const k2 = `${after.label}|${after.name}|${Math.round(after.x)}|${Math.round(after.y)}`;
          seen.add(k2); out.stops += 1;
          if (!after.name) out.unnamed.push(after.label);
          const v2 = await focusIndicatorVisible(page, after);
          if (v2 === null) out.notJudged += 1; else if (!v2) out.noIndicator.push(`${after.label} "${after.name.slice(0, 30)}"`);
        }
      }
      continue;
    }
    if (seen.has(key) && i > 0) { out.cycled = true; break; }
    seen.add(key);
    if (prev === key) { same += 1; if (same > 2) { out.trap = true; break; } } else same = 0;
    prev = key;
    out.stops += 1;
    if (!info.name) out.unnamed.push(info.label);
    if (out.sample.length < 6) out.sample.push(`${info.label} "${info.name.slice(0, 40)}"`);
    const vis = await focusIndicatorVisible(page, info);
    if (vis === null) out.notJudged += 1; else if (!vis) out.noIndicator.push(`${info.label} "${info.name.slice(0, 30)}"`);
  }
  return out;
}

async function smallTargets(page) {
  return page.evaluate(() => {
    const sel = "a[href],button,input:not([type=hidden]),select,textarea,[role=button],[role=link],[tabindex]:not([tabindex='-1'])";
    return [...document.querySelectorAll(sel)].filter((e) => {
      const r = e.getBoundingClientRect();
      const cs = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && (r.width < 24 || r.height < 24);
    }).slice(0, 12).map((e) => `${e.tagName.toLowerCase()} "${(e.textContent ?? "").trim().slice(0, 20)}" ${Math.round(e.getBoundingClientRect().width)}x${Math.round(e.getBoundingClientRect().height)}`);
  });
}

async function axeScan(page, source) {
  if (!source) return { ran: false, reason: "axe-core not found (set AXE_PATH or install axe-core)" };
  await page.evaluate(source);
  const r = await page.evaluate(async () => {
    const res = await window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"] } });
    return { version: window.axe.version, violations: res.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help, sample: v.nodes.slice(0, 3).map((n) => n.target.join(" ")),
      contrast: v.id === "color-contrast" ? v.nodes.slice(0, 8).map((n) => { const d = n.any?.[0]?.data ?? {}; return `${n.target.join(" ").slice(0, 40)} ${d.fgColor} on ${d.bgColor} = ${d.contrastRatio} (needs ${d.expectedContrastRatio})`; }) : undefined })), passes: res.passes.length, incomplete: res.incomplete.map((v) => v.id) };
  });
  return { ran: true, ...r };
}

async function signIn(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle", timeout: 60_000 });
  const submit = page.getByRole("button", { name: /Enter the harness/i });
  await page.waitForFunction(() => {
    const b = [...document.querySelectorAll("button")].find((x) => /Enter the harness/i.test(x.textContent ?? ""));
    return !!b && !b.disabled; // hydration has run
  }, null, { timeout: 30_000 });
  await page.getByPlaceholder("you@team.dev").fill(`browser-check-${Date.now().toString(36)}-${Math.floor(Math.random() * 9999)}@harness.dev`);
  await submit.click();
  await page.waitForFunction(() => !!window.localStorage.getItem("harness.session"), null, { timeout: 30_000 });
  return { ctx, page };
}

async function seedRun(page) {
  await page.goto(`${BASE}/demo`, { waitUntil: "networkidle", timeout: 60_000 });
  const seedButton = page.getByTestId("demo-seed-button");
  await seedButton.waitFor({ state: "visible", timeout: 30_000 });
  await page.waitForTimeout(600); // let the click handler hydrate before clicking
  await seedButton.click();
  await page.waitForURL(/\/projects\/[^/]+\/runs\/[^/?]+/, { timeout: 60_000, waitUntil: "domcontentloaded" });
  const seg = new URL(page.url()).pathname.split("/").filter(Boolean);
  return { project: seg[1], run: seg[3], runPath: `/projects/${seg[1]}/runs/${seg[3]}` };
}

function resolvePath(pg, seed) {
  if (!pg.path.startsWith("DYNAMIC:")) return pg.path;
  const which = pg.path.slice(8);
  if (which === "planning") return `/projects/${seed.project}/planning`;
  if (which === "tree") return `/projects/${seed.project}/tree`;
  if (which === "checkpoints") return `${seed.runPath}/checkpoints`;
  if (which === "report") return `${seed.runPath}/report`;
  return seed.runPath;
}

const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM || undefined, args: ["--no-sandbox"] });
const axeSrc = axeSource();
const report = { base: BASE, browser: browser.version(), axe: axeSrc ? "present" : "absent", data: "demo seed + throwaway login (synthetic)", results: [] };
let hardFailures = 0;
const fail = (msg) => { hardFailures += 1; return `FAIL ${msg}`; };

// One sign-in and one demo seed per viewport: the seeded run belongs to that
// viewport's throwaway user, so every run route is a real, accessible run.
for (const vp of VIEWPORTS) {
  const { ctx, page } = await signIn(browser);
  await page.setViewportSize({ width: vp.width, height: vp.height });
  const seed = await seedRun(page);
  const requests = [];
  page.on("request", (r) => requests.push(`${r.method()} ${new URL(r.url()).pathname}`));
  for (const pg of PAGES) {
    const path = resolvePath(pg, seed);
    const response = await page.goto(BASE + path, { waitUntil: "domcontentloaded", timeout: 60_000 });
    await page.waitForTimeout(2000);
    const landed = new URL(page.url()).pathname;
    const r = { page: pg.name, path, viewport: vp.name, status: response?.status(), landed, notes: [] };
    if (landed !== path) r.notes.push(fail(`redirected away from ${path} to ${landed}`));
    r.overflow = await overflow(page);
    if (r.overflow.overflowing) r.notes.push(fail(`horizontal overflow ${r.overflow.scrollWidth} > ${r.overflow.innerWidth}: ${r.overflow.wide.join("; ")}`));
    // Full pixel-comparison keyboard walk once per route (375 px); other
    // widths still record overflow, axe and target size.
    r.keyboard = vp.name === "375x667" ? await keyboardWalk(page, pg) : { recorded: false };
    const k = r.keyboard;
    if (k.recorded !== false) {
      if (k.stops === 0 && !pg.allowNoStops) r.notes.push(fail("no tab stops"));
      if (k.trap) r.notes.push(fail("keyboard trap"));
      if (pg.expectSkipLink && !/skip/i.test(k.skipLink?.name ?? "")) r.notes.push(fail(`first tab stop is not a skip link: ${JSON.stringify(k.skipLink)}`));
      if (pg.expectSkipLink && k.skipLink?.landed && !k.skipLink.nextStopInMain) r.notes.push(fail(`skip link did not move focus into <main>: ${JSON.stringify(k.skipLink.landed)}`));
      if (k.unnamed.length) r.notes.push(fail(`tab stops without an accessible name: ${k.unnamed.slice(0, 5).join(", ")}`));
      if (k.noIndicator.length) r.notes.push(fail(`no visible focus change on: ${k.noIndicator.slice(0, 5).join(", ")}`));
    }
    if (pg.expectTerminal) {
      r.terminalPanel = await page.getByRole("heading", { name: /Terminal/ }).isVisible().catch(() => false);
      if (!r.terminalPanel) r.notes.push(fail("the terminal panel heading is not on the run page"));
    }
    r.smallTargets = await smallTargets(page);
    r.axe = await axeScan(page, axeSrc);
    if (r.axe.ran && r.axe.violations.length) r.notes.push(fail(`axe violations: ${r.axe.violations.map((v) => `${v.id}:${v.nodes}`).join(", ")}`));
    report.results.push(r);
  }

  // Keyboard-only direction send and history log on the seeded run page, once per viewport at phone width.
  if (vp.name === "375x667") {
    const path = seed.runPath;
    await page.goto(BASE + path, { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(1500);
    const before = requests.length;
    const action = { name: "keyboard-only: send a direction to the agent", ok: false, detail: "" };
    try {
      let reached = null;
      for (let i = 0; i < 80 && !reached; i += 1) {
        await page.keyboard.press("Tab");
        reached = await page.evaluate(() => {
          const a = document.activeElement;
          return /Direction for the agent/i.test(a?.getAttribute("aria-label") ?? "") ? a.getAttribute("aria-label") : null;
        });
      }
      if (reached) {
        await page.keyboard.type("Use three retries");
        for (let i = 0; i < 12 && !action.ok; i += 1) {
          await page.keyboard.press("Tab");
          const f = await page.evaluate(() => {
            const a = document.activeElement;
            return { name: a?.getAttribute("aria-label") || a?.textContent?.trim() || "", tag: a?.tagName?.toLowerCase() };
          });
          if (/^Send$/i.test(f.name) && f.tag === "button") {
            await page.keyboard.press("Enter");
            await page.waitForTimeout(1200);
            action.ok = requests.slice(before).some((q) => q.startsWith("POST ") && q.includes("/redirect"));
            action.detail = `typed with the keyboard, reached "${f.name}" in ${i + 1} Tab(s), Enter pressed; POST redirect seen: ${action.ok}`;
          }
        }
        if (!action.ok && !action.detail) action.detail = "direction box reached, but the Send button was not reached within 12 Tabs";
      } else action.detail = "Direction for the agent textbox not reached within 80 Tabs";
    } catch (e) {
      action.detail = `could not run: ${String(e.message).split("\n")[0]}`;
    }
    report.keyboardAction = action;
    if (!action.ok) hardFailures += 1;

    const jump = { name: "keyboard-only: history log, Jump to latest", ok: false, detail: "" };
    try {
      const log = page.getByRole("log", { name: "Collaboration history" });
      await log.waitFor({ timeout: 15_000 });
      await log.evaluate((el) => { el.scrollTop = 0; });
      const btn = page.getByRole("button", { name: /^Jump to latest/ });
      await btn.waitFor({ timeout: 5_000 });
      await btn.focus();
      await page.keyboard.press("Enter");
      await page.waitForTimeout(500);
      const where = await page.evaluate(() => {
        const a = document.activeElement; const items = [...document.querySelectorAll('[role="log"] li')];
        return { tag: a?.tagName?.toLowerCase(), inLog: !!a?.closest?.('[role="log"]'), isLast: a === items[items.length - 1] };
      });
      jump.ok = where.tag === "li" && where.inLog && where.isLast;
      jump.detail = `after Enter on "Jump to latest": focus is on ${where.tag}${where.isLast ? " (the newest entry)" : ""}, in log: ${where.inLog}`;
    } catch (e) {
      jump.detail = `could not run: ${String(e.message).split("\n")[0]}`;
    }
    report.jumpToLatest = jump;
    if (!jump.ok) hardFailures += 1;
  }
  await ctx.close();
}

await browser.close();

for (const r of report.results) {
  const k = r.keyboard;
  const axe = r.axe.ran ? `axe ${r.axe.violations.length} rule(s) violated` + (r.axe.violations.length ? ` [${r.axe.violations.map((v) => `${v.id}:${v.nodes}`).join(", ")}]` : "") : "axe not run";
  const kb = k.recorded === false ? "keyboard=n/a" : `stops=${k.stops} unnamed=${k.unnamed.length} noFocusChange=${k.noIndicator.length} unjudged=${k.notJudged} trap=${k.trap}`;
  console.log(`${r.page.padEnd(22)} ${r.viewport.padEnd(9)} overflow=${r.overflow.overflowing ? "YES" : (r.overflow.tableOnly ? "table" : "no")}  ${kb}${r.terminalPanel === undefined ? "" : `  terminal-panel=${r.terminalPanel ? "shown" : "MISSING"}`}  small<24px=${r.smallTargets.length}  ${axe}`);
  for (const n of r.notes) console.log(`    ${n}`);
}
if (report.keyboardAction) console.log(`keyboard action: ${report.keyboardAction.ok ? "ok" : "FAIL"} (${report.keyboardAction.detail})`);
if (report.jumpToLatest) console.log(`history log: ${report.jumpToLatest.ok ? "ok" : "FAIL"} (${report.jumpToLatest.detail})`);
console.log(`hard failures: ${hardFailures}`);
if (jsonOut) writeFileSync(jsonOut, JSON.stringify(report, null, 2));
process.exit(hardFailures ? 1 : 0);
