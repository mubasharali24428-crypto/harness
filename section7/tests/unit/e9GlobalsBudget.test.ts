import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// E9 exit wants globals.css to shrink over time; this pin stops silent growth
// until the dedicated CSS deletion lane runs.
describe("E9 globals.css budget", () => {
  it("stays within the lane cap until the R-phase cleanup lands", () => {
    const lines = readFileSync(join(process.cwd(), "app/globals.css"), "utf8").split("\n").length;
    expect(lines).toBeLessThanOrEqual(2150);
  });
});