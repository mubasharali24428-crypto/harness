// ui/Button — DS lane (M14-W4), E1. The `.btn` family from globals.css as a
// typed component: variant (secondary | primary | danger) × size (sm = the
// .btn box, md = the form-input-height match). One face for every button.
//
// A11y: renders a native <button type="button"> unless `type` is given (callers
// pass "submit" inside forms), forwards disabled natively. Focus rings come
// from the GLOBAL :focus-visible rule in globals.css (F1b lane) — no JS
// focus-detection here, so mouse clicks never paint a ring and keyboard tabs
// always do. Loading swaps the label for an aria-busy state with the pending
// text announced.

import * as React from "react";
import { space } from "../tokens";
import { cx } from "./lib";

export type ButtonVariant = "secondary" | "primary" | "danger" | "accent";
export type ButtonSize = "sm" | "md";

export interface ButtonProps {
  /** Visual weight. secondary = plain .btn, primary = green action,
   *  danger = red destructive, accent = solid accent fill (chips/CTAs). */
  variant?: ButtonVariant;
  size?: ButtonSize;
  /** Replaces children while a mutation is in flight; sets aria-busy and
   *  disables the button (matches "Removing…"-style flows). */
  loading?: boolean;
  /** Label shown while loading; falls back to the current children. */
  loadingText?: string;
  children: React.ReactNode;
  type?: "button" | "submit";
  onClick?: (e: React.MouseEvent<HTMLButtonElement>) => void;
  onMouseEnter?: (e: React.MouseEvent<HTMLButtonElement>) => void;
  disabled?: boolean;
  className?: string;
  style?: React.CSSProperties;
  testId?: string;
}

// E1: Button renders the global .btn classes, so <Button> and the many
// className="btn" call sites share ONE face, including the hover and press
// states the old inline-styled version lacked. "accent" is kept as an alias of
// "primary" for existing callers.
const VARIANT_CLASS: Record<ButtonVariant, string> = {
  secondary: "",
  primary: "primary",
  danger: "danger",
  accent: "primary",
};

/** md keeps the form-input height rhythm (the only size the .btn class lacks). */
const SIZE_STYLE: Record<ButtonSize, React.CSSProperties | undefined> = {
  sm: undefined,
  md: { padding: `${space.lg}px ${space.controlPadX}px` },
};

export function Button({
  variant = "secondary",
  size = "sm",
  loading = false,
  loadingText,
  children,
  type = "button",
  onClick,
  onMouseEnter,
  disabled = false,
  className,
  style,
  testId,
  ...rest
}: ButtonProps & Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, "style" | "className" | "children" | "type" | "onClick" | "onMouseEnter" | "disabled">) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      onClick={onClick}
      onMouseEnter={onMouseEnter}
      className={cx("btn", VARIANT_CLASS[variant], className)}
      {...rest}
      data-testid={testId}
      style={{
        ...SIZE_STYLE[size],
        ...style,
      }}
    >
      {loading ? (loadingText ?? children) : children}
    </button>
  );
}
