"use client";

// E6 — dismissible five-step coach for ?demo=1 replay landings.

import * as React from "react";
import { Button } from "@/components/ui";
import type { PaneId } from "@/components/workspace/panes";
import {
  GUIDED_DEMO_STEPS,
  clampStepIndex,
  dismissGuidedDemo,
  guidedDemoDismissed,
} from "@/lib/guidedDemoTour";

export function GuidedDemoTour({ onOpenPane }: { onOpenPane: (pane: PaneId | null) => void }) {
  const [open, setOpen] = React.useState(false);
  const [step, setStep] = React.useState(0);

  React.useEffect(() => {
    setOpen(!guidedDemoDismissed());
  }, []);

  const current = GUIDED_DEMO_STEPS[step];

  React.useEffect(() => {
    if (!open || !current) return;
    if (current.pane) onOpenPane(current.pane);
    const el = document.querySelector(`[data-testid="${current.targetTestId}"]`);
    el?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    el?.classList.add("ws-tour-target");
    return () => {
      el?.classList.remove("ws-tour-target");
    };
  }, [open, step, current, onOpenPane]);

  const finish = React.useCallback(() => {
    dismissGuidedDemo();
    setOpen(false);
  }, []);

  if (!open || !current) return null;

  const last = step === GUIDED_DEMO_STEPS.length - 1;

  return (
    <div className="guided-demo-tour" role="dialog" aria-modal="true" aria-labelledby="guided-demo-title"
      data-testid="guided-demo-tour">
      <p className="guided-demo-step" data-testid="guided-demo-progress">
        Step {step + 1} of {GUIDED_DEMO_STEPS.length}
      </p>
      <h2 id="guided-demo-title">{current.title}</h2>
      <p>{current.body}</p>
      <div className="guided-demo-actions">
        <Button type="button" size="sm" variant="secondary" disabled={step === 0}
          testId="guided-demo-back"
          onClick={() => setStep((i) => clampStepIndex(i - 1))}>
          Back
        </Button>
        {last ? (
          <Button type="button" size="sm" variant="primary" testId="guided-demo-done" onClick={finish}>
            Got it
          </Button>
        ) : (
          <Button type="button" size="sm" variant="primary" testId="guided-demo-next"
            onClick={() => setStep((i) => clampStepIndex(i + 1))}>
            Next
          </Button>
        )}
        <button type="button" className="guided-demo-skip" data-testid="guided-demo-dismiss" onClick={finish}>
          Dismiss tour
        </button>
      </div>
    </div>
  );
}