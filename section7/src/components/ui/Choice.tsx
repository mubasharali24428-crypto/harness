// ui/Choice — E1. Checkbox (native input, so Space toggles and forms submit it)
// and Switch (a button with role="switch" for settings that apply at once).
// Both reach the 24-px target (WCAG 2.5.8) and draw their boundary in
// --border-strong, which clears 3:1 on every surface (themeContrast.test.ts).

import * as React from "react";
import { cx } from "./lib";

export interface CheckboxProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "type" | "className"> {
  label: string;
  /** Secondary line under the label. */
  description?: string;
  /** Mixed state (e.g. "some rows selected"); announced as "mixed". */
  indeterminate?: boolean;
  className?: string;
}

export function Checkbox({ label, description, indeterminate, className, id, ...rest }: CheckboxProps) {
  const auto = React.useId();
  const fid = id ?? `c${auto.replace(/[^a-zA-Z0-9_-]/g, "")}`;
  const ref = React.useRef<HTMLInputElement | null>(null);
  React.useEffect(() => {
    if (ref.current) ref.current.indeterminate = Boolean(indeterminate);
  }, [indeterminate]);
  const descId = description ? `${fid}-desc` : undefined;
  return (
    <div className={cx("flex items-start gap-2", className)}>
      <input
        {...rest}
        ref={ref}
        id={fid}
        type="checkbox"
        aria-describedby={descId}
        className="m-0 cursor-pointer disabled:cursor-not-allowed"
        style={{ accentColor: "var(--accent-strong)" }}
      />
      <div className="grid gap-0.5 pt-0.5">
        <label htmlFor={fid} className={cx("text-sm text-text", rest.disabled ? "text-muted" : "cursor-pointer")}>
          {label}
        </label>
        {description ? (
          <p id={descId} className="m-0 text-xs text-muted">
            {description}
          </p>
        ) : null}
      </div>
    </div>
  );
}

export interface SwitchProps {
  checked: boolean;
  onCheckedChange: (next: boolean) => void;
  /** Visible label; the whole row is the 24-px target and the accessible name. */
  label: string;
  disabled?: boolean;
  /** Why it is disabled — shown on hover and focus (rule 3). */
  disabledReason?: string;
  className?: string;
  testId?: string;
}

export function Switch({ checked, onCheckedChange, label, disabled, disabledReason, className, testId }: SwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      title={disabled ? disabledReason : undefined}
      onClick={() => onCheckedChange(!checked)}
      data-testid={testId}
      className={cx(
        "group inline-flex min-h-6 cursor-pointer items-center gap-2 border-0 bg-transparent p-0 text-sm text-text",
        "disabled:cursor-not-allowed disabled:opacity-55",
        className,
      )}
      style={{ font: "inherit" }}
    >
      <span
        aria-hidden="true"
        className={cx(
          "relative inline-flex h-5 w-9 shrink-0 items-center rounded-pill border border-strong bg-panel-2",
          "transition-colors duration-120 ease-enter",
          "group-aria-checked:border-accent-strong group-aria-checked:bg-accent-strong",
        )}
      >
        <span
          className={cx(
            "absolute left-0.5 size-3.5 rounded-pill bg-muted",
            "transition-transform duration-120 ease-enter",
            "group-aria-checked:translate-x-4 group-aria-checked:bg-on-accent",
          )}
        />
      </span>
      <span>{label}</span>
    </button>
  );
}
