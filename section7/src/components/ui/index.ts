// ui/ — Mission 14 Wave 4, DS lane (Squad ALPHA). Shared design-system
// primitives for section7. This directory is the DS lane's EXCLUSIVE territory
// (W4 graph): feature lanes consume via `@/components/ui` but never edit it.
//
// Constraints honored by every file here:
//   • tokens come from ../tokens.ts — no page-local color/scale literals;
//   • inline styles only (no CSS imports) so vitest's node environment renders
//     them without extra config, matching the repo's SSR-string test style;
//   • runtime colors reference globals.css vars via cssVar() where possible,
//     so a future retheme of :root flows through automatically;
//   • aria-complete and keyboard-operable; focus-visible styled.

export { Pill, StatusPill } from "./Pill";
export type { PillProps } from "./Pill";
export { Button } from "./Button";
export type { ButtonProps, ButtonVariant, ButtonSize } from "./Button";
export { Card, cardTitleStyle } from "./Card";
export type { CardProps } from "./Card";
export { Table, cellStyle } from "./Table";
export type { TableProps } from "./Table";
export { Modal } from "./Modal";
export type { ModalProps } from "./Modal";
export { Notice } from "./Notice";
export type { NoticeProps, NoticeTone } from "./Notice";

// E1 design system additions (hand-written per the D-U1 amendment; native
// elements first, no Radix). /dev/ui renders every one in every state.
export { Input, Textarea, Select } from "./Field";
export type { FieldProps, InputProps, TextareaProps, SelectProps, SelectOption } from "./Field";
export { Checkbox, Switch } from "./Choice";
export type { CheckboxProps, SwitchProps } from "./Choice";
export { Tabs, TabNav } from "./Tabs";
export type { TabItem, TabsProps, TabNavProps } from "./Tabs";
export { Tooltip, Popover, DropdownMenu, tooltipNext, menuKeyAction } from "./Floating";
export type { TooltipProps, PopoverProps, DropdownMenuProps, MenuItem } from "./Floating";
export { Sheet } from "./Sheet";
export type { SheetProps } from "./Sheet";
export { Toaster, toast, toasts, createToastStore, autoDismisses } from "./Toast";
export type { ToastItem, ToastTone } from "./Toast";
export { Badge, Kbd, Skeleton, IconButton } from "./Display";
export type { BadgeTone, IconButtonProps } from "./Display";
export { cx, rovingIndex, placeFloating } from "./lib";
// Loading / empty / error states already live in ../States (used app-wide);
// re-exported so the design system has one import path.
export { LoadingState, EmptyState, ErrorState } from "../States";
