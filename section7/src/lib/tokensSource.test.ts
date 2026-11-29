// E1(b) — one token source. app/tokens.css holds every raw value; tokens.ts only
// names colours (var() refs) and mirrors numeric scales for inline styles. This
// pins that the two cannot drift and that no raw colour hides in the TS mirror.
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { colors, cssVar, fontSize, motion, radius, space } from "@/components/tokens";

const tokenCss = readFileSync(join(__dirname, "../../app/tokens.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
const globalsCss = readFileSync(join(__dirname, "../../app/globals.css"), "utf8");
const tokensTs = readFileSync(join(__dirname, "../components/tokens.ts"), "utf8");

function decl(name: string): string | undefined {
  return tokenCss.match(new RegExp(`${name}:\\s*([^;]+);`))?.[1].trim();
}
const px = (name: string) => Number(decl(name)?.replace("px", ""));

describe("tokens.css is the single source", () => {
  it("globals.css imports it and declares no colour token of its own", () => {
    expect(globalsCss).toContain('@import "./tokens.css";');
    expect(globalsCss).not.toMatch(/^\s*--(bg|panel|text|accent|border|green|red|yellow|blue|neutral-\d+):/m);
    expect(globalsCss).not.toMatch(/^@theme/m);
  });

  it("type scale is the owner-approved 11/13/15/20 (D-U5)", () => {
    expect([px("--text-xs"), px("--text-sm"), px("--text-md"), px("--text-lg")]).toEqual([11, 13, 15, 20]);
    expect([fontSize.xs, fontSize.sm, fontSize.md, fontSize.xl]).toEqual([11, 13, 15, 20]);
  });

  it("Tailwind default scales are reset so no fifth size or second palette exists", () => {
    for (const ns of ["--text-*", "--color-*", "--radius-*", "--font-weight-*", "--shadow-*"]) {
      expect(tokenCss).toContain(`${ns}: initial;`);
    }
  });

  it("space, radius and motion in tokens.ts match the CSS", () => {
    expect(px("--spacing")).toBe(4);
    expect([space.xs, space.sm, space.md, space.lg, space.xl, space.xxl]).toEqual(
      [1, 2, 3, 4, 5, 6].map((i) => px(`--space-${i}`)),
    );
    expect(radius.md).toBe(px("--radius-sm"));
    expect(radius.lg).toBe(px("--radius-md"));
    expect([motion.fast, motion.base, motion.slow]).toEqual(
      [1, 2, 3].map((i) => Number(decl(`--dur-${i}`)?.replace("ms", ""))),
    );
    expect([motion.fast, motion.base, motion.slow]).toEqual([120, 180, 240]);
  });

  it("neutral scale has 13 steps in both themes", () => {
    const light = tokenCss.slice(tokenCss.indexOf(':root[data-theme="light"]'));
    for (let i = 0; i <= 12; i += 1) {
      expect(decl(`--neutral-${i}`), `dark --neutral-${i}`).toMatch(/^#[0-9a-f]{6}$/i);
      expect(light).toMatch(new RegExp(`--neutral-${i}:\\s*#[0-9a-f]{6};`, "i"));
    }
  });

  it("every colour role in tokens.ts is a var() that tokens.css declares", () => {
    for (const [key, value] of Object.entries(colors)) {
      const name = value.match(/^var\((--[\w-]+)\)$/)?.[1];
      expect(name, `${key} must be a var() reference`).toBeTruthy();
      expect(decl(name!), `${name} declared in tokens.css`).toBeTruthy();
      expect(cssVar(key as keyof typeof colors)).toBe(value);
    }
  });

  it("tokens.ts holds no raw colour", () => {
    expect(tokensTs).not.toMatch(/#[0-9a-f]{6}\b|rgba?\(/i);
  });

  it("globals.css defines no class that shadows a Tailwind utility the primitives use", () => {
    // Unlayered rules beat the utilities layer, so a legacy `.grid` silently
    // replaced every primitive's `grid` (auto-fit 280-px columns). Never again.
    const css = globalsCss.replace(/\/\*[\s\S]*?\*\//g, "");
    for (const name of ["grid", "flex", "block", "hidden", "inline-flex", "fixed", "relative", "absolute", "border", "rounded", "shadow", "truncate", "transition", "contents", "table"]) {
      expect(css, `.${name}`).not.toMatch(new RegExp(`\\.${name}(?![\\w-])`));
    }
  });
});
