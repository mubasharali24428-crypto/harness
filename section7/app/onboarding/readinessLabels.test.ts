import { describe, expect, it } from "vitest";
import { readinessComponentLabel } from "./readinessLabels";

describe("readinessComponentLabel", () => {
  it("maps engine codes to plain words", () => {
    expect(readinessComponentLabel("ENGINE_LIVE")).toBe("Execution engine");
  });
});