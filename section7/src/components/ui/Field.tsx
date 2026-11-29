// ui/Field — E1. Input, Textarea and Select on one labelled frame. The controls
// keep the app's global element look (globals.css base rules for input, select,
// textarea), so migrating a page changes wiring, not appearance. The frame adds
// what hand-rolled fields kept forgetting: a real <label>, a hint and an error
// tied to the control with aria-describedby, and aria-invalid. The invalid
// border is inline because the unlayered base rule would beat a utility class.

import * as React from "react";
import { cx } from "./lib";

export interface FieldProps {
  /** Visible label (also the accessible name). */
  label: string;
  /** Keep the label for assistive tech only (compact toolbars). */
  hideLabel?: boolean;
  /** One line of help under the control. */
  hint?: string;
  /** Plain-sentence error; marks the control invalid and is announced. */
  error?: string | null;
  className?: string;
}

interface FrameProps extends FieldProps {
  id: string;
  required?: boolean;
  children: React.ReactNode;
}

export function fieldIds(id: string, hint?: string, error?: string | null) {
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [hintId, errorId].filter(Boolean).join(" ") || undefined;
  return { hintId, errorId, describedBy };
}

function FieldFrame({ id, label, hideLabel, hint, error, required, className, children }: FrameProps) {
  const { hintId, errorId } = fieldIds(id, hint, error);
  return (
    <div className={cx("grid gap-1", className)}>
      <label htmlFor={id} className={hideLabel ? "sr-only" : "text-sm text-text-2"}>
        {label}
        {required ? (
          <span aria-hidden="true" className="text-muted">
            {" "}
            (required)
          </span>
        ) : null}
      </label>
      {children}
      {hint ? (
        <p id={hintId} className="m-0 text-xs text-muted">
          {hint}
        </p>
      ) : null}
      {error ? (
        // role="alert": errors here arrive after a submit, and an alert is
        // announced when it is inserted (a plain description is only read on focus).
        <p id={errorId} role="alert" className="m-0 text-xs text-danger">
          {error}
        </p>
      ) : null}
    </div>
  );
}

const INVALID: React.CSSProperties = { borderColor: "var(--danger-fg)" };

function useFieldId(id?: string): string {
  const auto = React.useId();
  return id ?? `f${auto.replace(/[^a-zA-Z0-9_-]/g, "")}`;
}

function wire(
  id: string,
  p: FieldProps,
  ariaDescribedBy?: string,
  ariaInvalid?: React.AriaAttributes["aria-invalid"],
) {
  const { describedBy } = fieldIds(id, p.hint, p.error);
  return {
    id,
    // A caller may mark a field invalid when the message lives elsewhere (one
    // notice for two related fields); our own error always wins.
    "aria-invalid": p.error ? true : ariaInvalid,
    "aria-describedby": [describedBy, ariaDescribedBy].filter(Boolean).join(" ") || undefined,
  } as const;
}

export type InputProps = FieldProps & Omit<React.InputHTMLAttributes<HTMLInputElement>, "className">;

export function Input({ label, hideLabel, hint, error, className, id, style, ...rest }: InputProps) {
  const fid = useFieldId(id);
  const f = { label, hideLabel, hint, error };
  return (
    <FieldFrame id={fid} {...f} required={rest.required} className={className}>
      <input
        {...rest}
        {...wire(fid, f, rest["aria-describedby"], rest["aria-invalid"])}
        className="w-full"
        style={{ ...(error ? INVALID : undefined), ...style }}
      />
    </FieldFrame>
  );
}

export type TextareaProps = FieldProps & Omit<React.TextareaHTMLAttributes<HTMLTextAreaElement>, "className">;

export function Textarea({ label, hideLabel, hint, error, className, id, style, ...rest }: TextareaProps) {
  const fid = useFieldId(id);
  const f = { label, hideLabel, hint, error };
  return (
    <FieldFrame id={fid} {...f} required={rest.required} className={className}>
      <textarea
        {...rest}
        {...wire(fid, f, rest["aria-describedby"], rest["aria-invalid"])}
        className="w-full"
        style={{ ...(error ? INVALID : undefined), ...style }}
      />
    </FieldFrame>
  );
}

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}

export type SelectProps = FieldProps &
  Omit<React.SelectHTMLAttributes<HTMLSelectElement>, "className" | "children"> & {
    options: SelectOption[];
    /** Shown first with an empty value (e.g. "Choose a role"). */
    placeholder?: string;
  };

/** Native <select>: full keyboard, type-ahead and phone pickers for free. */
export function Select({
  label,
  hideLabel,
  hint,
  error,
  className,
  id,
  style,
  options,
  placeholder,
  ...rest
}: SelectProps) {
  const fid = useFieldId(id);
  const f = { label, hideLabel, hint, error };
  return (
    <FieldFrame id={fid} {...f} required={rest.required} className={className}>
      <select
        {...rest}
        {...wire(fid, f, rest["aria-describedby"], rest["aria-invalid"])}
        className="w-full"
        style={{ ...(error ? INVALID : undefined), ...style }}
      >
        {placeholder !== undefined ? <option value="">{placeholder}</option> : null}
        {options.map((o) => (
          <option key={o.value} value={o.value} disabled={o.disabled}>
            {o.label}
          </option>
        ))}
      </select>
    </FieldFrame>
  );
}
