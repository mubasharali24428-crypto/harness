import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// E9 exit wants globals.css to shrink over time; this pin stops silent growth.
// The 2026-12-05 deletion lane removed dead R1/R2 shell rules (2104 -> 1939).
describe("E9 globals.css budget", () => {
  it("stays within the pin", () => {
    const lines = readFileSync(join(process.cwd(), "app/globals.css"), "utf8").split("\n").length;
    expect(lines).toBeLessThanOrEqual(1940);
  });
});