import { describe, expect, it, vi } from "vitest";
import {
  GUIDED_DEMO_STEPS,
  clampStepIndex,
  dismissGuidedDemo,
  guidedDemoDismissed,
} from "./guidedDemoTour";

describe("guidedDemoTour", () => {
  it("defines five steps in master-prompt order", () => {
    expect(GUIDED_DEMO_STEPS.map((s) => s.id)).toEqual(["plan", "denial", "diff", "verdict", "cost"]);
  });

  it("clamps step indices", () => {
    expect(clampStepIndex(-1)).toBe(0);
    expect(clampStepIndex(99)).toBe(4);
  });

  it("persists dismiss in localStorage", () => {
    const store: Record<string, string> = {};
    const storage = {
      getItem: (k: string) => store[k] ?? null,
      setItem: (k: string, v: string) => { store[k] = v; },
      removeItem: (k: string) => { delete store[k]; },
      clear: () => { Object.keys(store).forEach((k) => delete store[k]); },
      key: () => null,
      length: 0,
    } as Storage;
    const prev = globalThis.window;
    vi.stubGlobal("window", { localStorage: storage });
    expect(guidedDemoDismissed()).toBe(false);
    dismissGuidedDemo();
    expect(guidedDemoDismissed()).toBe(true);
    if (prev === undefined) vi.unstubAllGlobals();
    else vi.stubGlobal("window", prev);
  });
});