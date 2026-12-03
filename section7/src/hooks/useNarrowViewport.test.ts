import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

describe("useNarrowViewport", () => {
  it("uses the same 900px breakpoint as globals.css", () => {
    const src = readFileSync(join(process.cwd(), "src/hooks/useNarrowViewport.ts"), "utf8");
    const css = readFileSync(join(process.cwd(), "app/globals.css"), "utf8");
    expect(src).toContain("max-width: 900px");
    expect(css).toMatch(/@media \(max-width: 900px\)/);
  });
});