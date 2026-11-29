// M-A3 — contrast regression guard.
//
// The light-theme audit measured the Settings hub links at 1.76:1 and the plan
// gate's "no-plan" pill at 2.54:1 because pill/anchor colours were dark-theme
// hex literals rather than theme tokens. This test pins the two things that
// let that happen: (1) every token pair the UI actually renders must clear
// WCAG AA in BOTH themes, and (2) the shared surfaces must consume var()
// tokens, never raw hex.
//
// Node-env test (no jsdom in this repo): it reads the stylesheet as text, so it
// runs in the same lane as the other pure frontend tests.
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";

const css = readFileSync(join(__dirname, "../../app/globals.css"), "utf8");
// E1: raw token values live in app/tokens.css; roles alias the neutral scale via var().
const tokenCss = readFileSync(join(__dirname, "../../app/tokens.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");

/** Parse declarations of every block matching `selector {` into one map (later wins). */
function blocks(selector: RegExp): Record<string, string> {
  const out: Record<string, string> = {};
  for (const b of tokenCss.matchAll(selector)) {
    for (const m of b[1].matchAll(/(--[\w-]+):\s*([^;]+);/g)) out[m[1]] = m[2].trim();
  }
  return out;
}

/** Follow var(--x) chains to a literal value. */
function resolve(map: Record<string, string>): Record<string, string> {
  const out: Record<string, string> = {};
  const get = (name: string, depth = 0): string => {
    const v = map[name];
    const ref = v?.match(/^var\((--[\w-]+)\)$/);
    return ref && depth < 10 ? get(ref[1], depth + 1) : v;
  };
  for (const k of Object.keys(map)) out[k] = get(k);
  return out;
}

const ROOT = blocks(/:root\s*\{([^}]*)\}/g);
const LIGHT_ONLY = blocks(/:root\[data-theme="light"\]\s*\{([^}]*)\}/g);
const DARK = resolve(ROOT);
const LIGHT = resolve({ ...ROOT, ...LIGHT_ONLY });

function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace("#", "");
  const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
  return [0, 2, 4].map((i) => parseInt(full.slice(i, i + 2), 16)) as [number, number, number];
}

function luminance([r, g, b]: [number, number, number]): number {
  const f = (v: number) => {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}

/** WCAG contrast ratio between two #rrggbb colours. */
export function contrast(a: string, b: string): number {
  const l1 = luminance(hexToRgb(a));
  const l2 = luminance(hexToRgb(b));
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

// Pairs the UI actually renders: foreground token on the surface it sits on.
const PAIRS: Array<{ name: string; fg: string; bg: string; min: number }> = [
  { name: "body text", fg: "--text", bg: "--bg", min: 4.5 },
  { name: "secondary text on panel", fg: "--text-2", bg: "--panel", min: 4.5 },
  { name: "muted text on panel", fg: "--muted", bg: "--panel", min: 4.5 },
  { name: "muted label on sidebar", fg: "--faint", bg: "--sidebar", min: 4.5 },
  { name: "link / accent on panel", fg: "--accent", bg: "--panel", min: 4.5 },
  { name: "success pill on panel", fg: "--green", bg: "--panel", min: 4.5 },
  { name: "warning pill on panel", fg: "--yellow", bg: "--panel", min: 4.5 },
  { name: "danger pill on panel", fg: "--red", bg: "--panel", min: 4.5 },
  { name: "info pill on panel", fg: "--blue", bg: "--panel", min: 4.5 },
  { name: "reviewing pill on panel", fg: "--violet", bg: "--panel", min: 4.5 },
  { name: "pr-opened pill on panel", fg: "--teal", bg: "--panel", min: 4.5 },
  { name: "input text on input", fg: "--text", bg: "--input", min: 4.5 },
  // E1 primitives.
  { name: "accent hover link on panel", fg: "--accent-hover", bg: "--panel", min: 4.5 },
  { name: "text on solid accent (primary button)", fg: "--on-accent", bg: "--accent-strong", min: 4.5 },
  { name: "placeholder / faint on field", fg: "--faint", bg: "--input", min: 4.5 },
  { name: "control boundary on panel (UI)", fg: "--border-strong", bg: "--panel", min: 3 },
  { name: "control boundary on raised control (UI)", fg: "--border-strong", bg: "--panel-2", min: 3 },
  { name: "control boundary on page (UI)", fg: "--border-strong", bg: "--bg", min: 3 },
  { name: "focus ring on panel (UI)", fg: "--accent", bg: "--panel", min: 3 },
  { name: "focus ring on page (UI)", fg: "--accent", bg: "--bg", min: 3 },
];

for (const [theme, map] of [
  ["dark", DARK],
  ["light", LIGHT],
] as const) {
  describe(`${theme} theme token palette`, () => {
    for (const pair of PAIRS) {
      it(`${pair.name} clears WCAG AA`, () => {
        const fg = map[pair.fg];
        const bg = map[pair.bg];
        expect(fg, `missing token ${pair.fg}`).toBeTruthy();
        expect(bg, `missing token ${pair.bg}`).toBeTruthy();
        expect(contrast(fg, bg)).toBeGreaterThanOrEqual(pair.min);
      });
    }
  });
}

// E1: status pills and badges are ink on a 14% tint of the same colour, laid on
// whatever surface holds them. Composite the tint and check every surface.
function rgbHex([r, g, b]: number[]): string {
  return `#${[r, g, b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
}
function tint(rgbVar: string, alpha: number, surface: string): string {
  const fg = rgbVar.split(",").map((v) => Number(v.trim()));
  const bg = hexToRgb(surface);
  return rgbHex(fg.map((v, i) => v * alpha + bg[i] * (1 - alpha)));
}
const TINTED: Array<[string, string, string]> = [
  ["success", "--green", "--success-rgb"],
  ["danger", "--red", "--danger-rgb"],
  ["warning", "--yellow", "--warn-rgb"],
  ["info", "--blue", "--info-rgb"],
  ["accent on info tint", "--accent", "--info-rgb"],
];
for (const [theme, map] of [
  ["dark", DARK],
  ["light", LIGHT],
] as const) {
  describe(`${theme} theme tinted pills and badges`, () => {
    for (const [name, ink, rgbVar] of TINTED) {
      // --panel-3 is only the .btn:hover face; no pill or badge is drawn on it.
      for (const surface of ["--bg", "--panel", "--panel-2"]) {
        it(`${name} ink on its tint over ${surface} clears 4.5:1`, () => {
          expect(contrast(map[ink], tint(map[rgbVar], 0.14, map[surface]))).toBeGreaterThanOrEqual(4.5);
        });
      }
    }
  });
}

describe("shared surfaces use tokens, not theme-specific literals", () => {
  it("status pills take their text colour from a variable", () => {
    const pillRules = css.slice(css.indexOf(".pill.green"), css.indexOf(".event-feed"));
    expect(pillRules).toContain("var(--green)");
    expect(pillRules).toContain("var(--yellow)");
    expect(pillRules).not.toMatch(/\.pill\.\w+\s*\{[^}]*color:\s*#/);
  });

  it("anchors are coloured by the accent token", () => {
    const anchorRule = css.slice(css.indexOf("a[href] {"), css.indexOf("a[href] {") + 260);
    expect(anchorRule).toContain("color: var(--accent)");
  });
});

describe("run surface components stay token-driven", () => {
  const sources: Array<[string, string]> = [
    ["StatusPanel", "../../src/components/StatusPanel.tsx"],
    ["CheckpointsPanel", "../../src/components/CheckpointsPanel.tsx"],
    ["planGate", "../../app/dashboard/planGate.tsx"],
  ];
  for (const [name, rel] of sources) {
    it(`${name} hardcodes no status colour`, () => {
      const src = readFileSync(join(__dirname, rel), "utf8");
      // #8ee5a1 / #a8a296 / #6cb8ff / #e5a814 are dark-theme values; on paper
      // they fall under AA, which is exactly how the audit found them.
      expect(src).not.toMatch(/#(8ee5a1|a8a296|6cb8ff|e5a814|c9a7ff|6cd5c0|93c5fd)/i);
    });
  }
});
