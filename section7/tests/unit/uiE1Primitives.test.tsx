// E1(c) — design-system primitives: states and keyboard behaviour.
// Node-env protocol (no jsdom in this repo): states are asserted on
// server-rendered markup; keyboard behaviour on the pure functions each
// component calls from its key handlers (rovingIndex, menuKeyAction,
// tooltipNext) and on placement (placeFloating). The real-browser pass is
// e2e/dev-ui.e2e.ts against /dev/ui.
import { describe, expect, it, vi } from "vitest";
import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";

vi.mock("next/navigation", () => ({ usePathname: () => "/settings/keys" }));

import {
  Badge,
  Checkbox,
  DropdownMenu,
  IconButton,
  Input,
  Kbd,
  Popover,
  Select,
  Sheet,
  Skeleton,
  Switch,
  TabNav,
  Tabs,
  Textarea,
  Toaster,
  Tooltip,
  autoDismisses,
  createToastStore,
  cx,
  menuKeyAction,
  placeFloating,
  rovingIndex,
  tooltipNext,
} from "@/components/ui";

const html = (el: React.ReactElement) => renderToStaticMarkup(el);
const attr = (markup: string, name: string) => [...markup.matchAll(new RegExp(`${name}="([^"]*)"`, "g"))].map((m) => m[1]);

describe("cx", () => {
  it("joins truthy class parts only", () => {
    expect(cx("a", false, null, undefined, "b", "")).toBe("a b");
  });
});

describe("rovingIndex (tabs ←/→, menus ↑/↓)", () => {
  const none = [false, false, false, false];
  it("moves and wraps in both directions", () => {
    expect(rovingIndex("ArrowRight", 0, none, "horizontal")).toBe(1);
    expect(rovingIndex("ArrowRight", 3, none, "horizontal")).toBe(0);
    expect(rovingIndex("ArrowLeft", 0, none, "horizontal")).toBe(3);
    expect(rovingIndex("ArrowDown", 1, none, "vertical")).toBe(2);
    expect(rovingIndex("ArrowUp", 0, none, "vertical")).toBe(3);
  });
  it("Home and End jump to the first and last enabled item", () => {
    const d = [true, false, false, true];
    expect(rovingIndex("Home", 2, d, "vertical")).toBe(1);
    expect(rovingIndex("End", 1, d, "vertical")).toBe(2);
  });
  it("skips disabled items", () => {
    expect(rovingIndex("ArrowDown", 0, [false, true, true, false], "vertical")).toBe(3);
    expect(rovingIndex("ArrowUp", 3, [false, true, true, false], "vertical")).toBe(0);
  });
  it("starts from nothing focused: next is first, previous is last", () => {
    expect(rovingIndex("ArrowDown", -1, none, "vertical")).toBe(0);
    expect(rovingIndex("ArrowUp", -1, none, "vertical")).toBe(3);
  });
  it("ignores keys of the other orientation and non-navigation keys", () => {
    expect(rovingIndex("ArrowDown", 0, none, "horizontal")).toBeNull();
    expect(rovingIndex("ArrowRight", 0, none, "vertical")).toBeNull();
    expect(rovingIndex("a", 0, none, "vertical")).toBeNull();
    expect(rovingIndex("Enter", 0, none, "vertical")).toBeNull();
  });
  it("returns null when every item is disabled", () => {
    expect(rovingIndex("ArrowDown", 0, [true, true], "vertical")).toBeNull();
  });
});

describe("placeFloating", () => {
  const vp = { width: 1000, height: 800 };
  const trigger = { top: 100, left: 200, width: 80, height: 30 };
  it("sits below the trigger, start-aligned, with a gap", () => {
    expect(placeFloating(trigger, { width: 160, height: 100 }, vp)).toEqual({ top: 136, left: 200, side: "bottom" });
  });
  it("flips above when there is no room below", () => {
    const low = { ...trigger, top: 740 };
    expect(placeFloating(low, { width: 160, height: 100 }, vp).side).toBe("top");
    expect(placeFloating(low, { width: 160, height: 100 }, vp).top).toBe(634);
  });
  it("centres and end-aligns", () => {
    expect(placeFloating(trigger, { width: 40, height: 20 }, vp, "bottom", "center").left).toBe(220);
    expect(placeFloating(trigger, { width: 160, height: 20 }, vp, "bottom", "end").left).toBe(120);
  });
  it("clamps inside the viewport with an 8-px margin (375-px phone)", () => {
    const phone = { width: 375, height: 667 };
    const right = { top: 100, left: 340, width: 30, height: 30 };
    expect(placeFloating(right, { width: 200, height: 50 }, phone).left).toBe(167);
    expect(placeFloating({ ...right, left: 2 }, { width: 200, height: 50 }, phone, "bottom", "end").left).toBe(8);
  });
});

describe("Input / Textarea / Select", () => {
  it("label is tied to the control; hint and error are its description", () => {
    const m = html(<Input id="email" label="Email" hint="We send the code here." error="Enter an email address." />);
    expect(m).toContain('<label for="email"');
    expect(m).toContain('id="email"');
    expect(m).toContain('aria-describedby="email-hint email-error"');
    expect(m).toContain('aria-invalid="true"');
    expect(m).toContain('id="email-error"');
    expect(m).toContain("Enter an email address.");
    expect(m).toContain("border-color:var(--danger-fg)");
  });
  it("valid state: no aria-invalid, no error line, no inline border", () => {
    const m = html(<Input id="n" label="Name" />);
    expect(m).not.toContain("aria-invalid");
    expect(m).not.toContain("aria-describedby");
    expect(m).not.toContain("danger");
  });
  it("disabled and required pass through; required is spoken from the attribute", () => {
    const m = html(<Input id="n" label="Name" required disabled />);
    expect(m).toMatch(/<input[^>]*required=""/);
    expect(m).toMatch(/<input[^>]*disabled=""/);
    expect(m).toContain('aria-hidden="true"');
  });
  it("hideLabel keeps the name for assistive tech only", () => {
    expect(html(<Input id="q" label="Search runs" hideLabel />)).toContain('class="sr-only"');
  });
  it("auto ids are unique and stable per field", () => {
    const m = html(
      <div>
        <Input label="A" />
        <Input label="B" />
      </div>,
    );
    const ids = attr(m, "for");
    expect(ids).toHaveLength(2);
    expect(ids[0]).not.toBe(ids[1]);
    expect(attr(m, "id")).toEqual(expect.arrayContaining(ids));
  });
  it("keeps a caller's aria-invalid when the message lives elsewhere; its own error wins", () => {
    expect(html(<Input id="q1" label="From" aria-invalid />)).toContain('aria-invalid="true"');
    expect(html(<Input id="q2" label="From" aria-invalid={false} error="Bad" />)).toContain('aria-invalid="true"');
  });
  it("keeps a caller's own aria-describedby", () => {
    expect(html(<Input id="k" label="Key" hint="h" aria-describedby="other" />)).toContain('aria-describedby="k-hint other"');
  });
  it("Textarea wires the same frame", () => {
    const m = html(<Textarea id="t" label="Reason" error="Say why." />);
    expect(m).toContain("<textarea");
    expect(m).toContain('aria-invalid="true"');
  });
  it("Select is a native select with options and an optional placeholder", () => {
    const m = html(
      <Select
        id="role"
        label="Role"
        placeholder="Choose a role"
        defaultValue=""
        options={[
          { value: "admin", label: "Admin" },
          { value: "guest", label: "Guest", disabled: true },
        ]}
      />,
    );
    expect(m).toContain('<select');
    expect(m).toMatch(/<option value=""( selected="")?>Choose a role<\/option>/);
    expect(m).toContain('<option value="guest" disabled="">Guest</option>');
  });
});

describe("Checkbox and Switch", () => {
  it("Checkbox is a native checkbox with its label and description", () => {
    const m = html(<Checkbox id="c" label="Email me" description="Once a day." defaultChecked />);
    expect(m).toContain('type="checkbox"');
    expect(m).toContain('<label for="c"');
    expect(m).toContain('aria-describedby="c-desc"');
    expect(m).toContain('checked=""');
    expect(m).not.toContain("aria-checked"); // not allowed on a native checkbox
  });
  it("Switch exposes role=switch and its state; the label is its name", () => {
    const on = html(<Switch checked onCheckedChange={() => {}} label="Verification first" />);
    expect(on).toContain('role="switch"');
    expect(on).toContain('aria-checked="true"');
    expect(on).toContain("Verification first");
    expect(html(<Switch checked={false} onCheckedChange={() => {}} label="x" />)).toContain('aria-checked="false"');
  });
  it("a disabled Switch says why on hover and focus (rule 3)", () => {
    const m = html(<Switch checked={false} onCheckedChange={() => {}} label="x" disabled disabledReason="Only an admin can change this." />);
    expect(m).toContain('disabled=""');
    expect(m).toContain('title="Only an admin can change this."');
  });
  it("Switch is a native button, so Space and Enter toggle it", () => {
    expect(html(<Switch checked={false} onCheckedChange={() => {}} label="x" />)).toMatch(/^<button type="button"/);
  });
});

describe("Tabs and TabNav", () => {
  const items = [
    { id: "a", label: "Overview", panel: <p>A</p> },
    { id: "b", label: "Keys", panel: <p>B</p> },
    { id: "c", label: "Billing", panel: <p>C</p>, disabled: true },
  ];
  it("tablist with one Tab stop: only the selected tab has tabindex 0", () => {
    const m = html(<Tabs label="Sections" items={items} defaultValue="b" />);
    expect(m).toContain('role="tablist"');
    expect(m).toContain('aria-label="Sections"');
    expect(attr(m, "aria-selected")).toEqual(["false", "true", "false"]);
    expect(attr(m, "tabindex").slice(0, 3)).toEqual(["-1", "0", "-1"]);
  });
  it("each tab controls its panel; only the active panel renders and shows", () => {
    const m = html(<Tabs label="Sections" items={items} defaultValue="a" />);
    const controls = attr(m, "aria-controls");
    expect(controls).toHaveLength(3);
    for (const id of controls) expect(m).toContain(`id="${id}"`);
    expect(m).toContain("<p>A</p>");
    expect(m).not.toContain("<p>B</p>");
    expect((m.match(/role="tabpanel"[^>]*hidden=""/g) ?? []).length).toBe(2);
  });
  it("defaults to the first enabled tab; disabled tabs are disabled", () => {
    const m = html(<Tabs label="S" items={[{ ...items[2] }, items[0]]} />);
    expect(attr(m, "aria-selected")).toEqual(["false", "true"]);
    expect(m).toMatch(/role="tab"[^>]*disabled=""/);
  });
  it("TabNav is navigation with aria-current, not a fake tablist", () => {
    const m = html(
      <TabNav
        label="Settings sections"
        current="/settings/keys"
        links={[
          { href: "/settings", label: "Overview" },
          { href: "/settings/keys", label: "API keys" },
        ]}
      />,
    );
    expect(m).toContain('<nav aria-label="Settings sections"');
    expect(m).not.toContain('role="tab');
    expect(m).toMatch(/href="\/settings\/keys"[^>]*aria-current="page"|aria-current="page"[^>]*href="\/settings\/keys"/);
    expect((m.match(/aria-current/g) ?? []).length).toBe(1);
  });
});

describe("Tooltip, Popover, DropdownMenu", () => {
  it("tooltip shows on hover and focus, hides on leave, blur and Esc", () => {
    expect(tooltipNext(false, "focus")).toBe(true);
    expect(tooltipNext(false, "pointerenter")).toBe(true);
    expect(tooltipNext(true, "pointerleave")).toBe(false);
    expect(tooltipNext(true, "blur")).toBe(false);
    expect(tooltipNext(true, "escape")).toBe(false);
  });
  it("tooltip text describes its trigger and lives in the top layer", () => {
    const m = html(
      <Tooltip content="Copies the run link">
        <button type="button">Copy</button>
      </Tooltip>,
    );
    const [describedBy] = attr(m, "aria-describedby");
    expect(m).toContain(`id="${describedBy}"`);
    expect(m).toContain('role="tooltip"');
    expect(m).toContain('popover="manual"');
  });
  it("describe={false} adds no description (IconButton already uses the text as its name)", () => {
    const m = html(
      <Tooltip content="Close" describe={false}>
        <button type="button" aria-label="Close">×</button>
      </Tooltip>,
    );
    expect(m).not.toContain("aria-describedby");
  });
  it("Popover: a button that toggles a named, non-modal dialog", () => {
    const m = html(
      <Popover label="Filter runs" trigger="Filters">
        <p>body</p>
      </Popover>,
    );
    const [target] = attr(m, "popoverTarget"); // React keeps the camelCase; HTML attributes are case-insensitive
    expect(m).toContain('aria-expanded="false"');
    expect(m).toContain(`aria-controls="${target}"`);
    expect(m).toMatch(new RegExp(`id="${target}"[^>]*popover="auto"[^>]*role="dialog"[^>]*aria-label="Filter runs"`));
  });
  it("DropdownMenu: menu button, menu items out of the Tab order, disabled explained", () => {
    const m = html(
      <DropdownMenu
        label="Run actions"
        trigger="Actions"
        items={[
          { id: "pause", label: "Pause", onSelect: () => {}, shortcut: "P" },
          { id: "stop", label: "Stop", onSelect: () => {}, danger: true, disabled: true, disabledReason: "The run has finished." },
        ]}
      />,
    );
    expect(m).toContain('aria-haspopup="menu"');
    expect(m).toContain('role="menu"');
    expect(m).toContain('aria-label="Run actions"');
    expect((m.match(/role="menuitem"/g) ?? []).length).toBe(2);
    expect((m.match(/role="menuitem"[^>]*tabindex="-1"/g) ?? []).length).toBe(2);
    expect(m).toContain('aria-disabled="true"');
    expect(m).toContain('title="The run has finished."');
    expect(m).toMatch(/<kbd aria-hidden="true"[^>]*>P<\/kbd>/);
  });
  it("Tab closes a menu; other keys are left to roving focus", () => {
    expect(menuKeyAction("Tab")).toBe("close");
    expect(menuKeyAction("ArrowDown")).toBeNull();
    expect(menuKeyAction("Escape")).toBeNull(); // the browser closes popovers on Esc
  });
});

describe("Sheet", () => {
  it("is a native dialog named by its title, with a visible Close", () => {
    const m = html(
      <Sheet open={false} onOpenChange={() => {}} title="Diff" description="3 files">
        <p>x</p>
      </Sheet>,
    );
    expect(m).toContain("<dialog");
    const [labelledBy] = attr(m, "aria-labelledby");
    expect(m).toContain(`id="${labelledBy}"`);
    expect(m).toContain(">Diff</h2>");
    expect(m).toContain(">Close</button>");
    expect(m).not.toMatch(/<dialog[^>]*\sopen/); // shown with showModal(), never the open attribute
  });
  it("bottom sheet uses the phone shape", () => {
    expect(html(<Sheet open={false} onOpenChange={() => {}} title="t" side="bottom"><p /></Sheet>)).toContain("rounded-t-md");
  });
});

describe("Toast", () => {
  it("adds, keeps at most 3, dismisses, and notifies subscribers", () => {
    const s = createToastStore();
    const seen: number[] = [];
    const off = s.subscribe(() => seen.push(s.get().length));
    const first = s.add("one");
    s.add("two");
    s.add("three", "success");
    s.add("four", "danger");
    expect(s.get().map((t) => t.message)).toEqual(["two", "three", "four"]);
    s.dismiss(first); // already dropped: no event
    s.dismiss(s.get()[0].id);
    expect(s.get().map((t) => t.message)).toEqual(["three", "four"]);
    off();
    s.add("five");
    expect(seen).toEqual([1, 2, 3, 3, 2]);
  });
  it("errors stay until dismissed; info and success leave on their own", () => {
    expect(autoDismisses("danger")).toBe(false);
    expect(autoDismisses("info")).toBe(true);
    expect(autoDismisses("success")).toBe(true);
  });
  it("the polite region is always present, even when empty", () => {
    const m = html(<Toaster store={createToastStore()} />);
    expect(m).toContain('role="status"');
    expect(m).toContain('aria-live="polite"');
  });
});

describe("Badge, Kbd, Skeleton, IconButton", () => {
  it("Badge always carries its text; tone only adds colour", () => {
    for (const tone of ["neutral", "accent", "success", "warning", "danger", "info"] as const) {
      const m = html(<Badge tone={tone}>admin</Badge>);
      expect(m).toContain(">admin</span>");
    }
    expect(html(<Badge tone="danger">x</Badge>)).toContain("text-danger");
  });
  it("Kbd renders a kbd element with an optional spoken label", () => {
    expect(html(<Kbd label="Command K">⌘K</Kbd>)).toBe(
      '<kbd aria-label="Command K" class="inline-flex min-w-5 items-center justify-center rounded-sm border border-border bg-panel-2 px-1 text-xs text-text-2">⌘K</kbd>',
    );
  });
  it("Skeleton is decorative", () => {
    expect(html(<Skeleton width={120} />)).toContain('aria-hidden="true"');
  });
  it("IconButton: the label is the name, the glyph is hidden, 24-px target met", () => {
    const m = html(<IconButton label="Open navigation" icon="☰" />);
    expect(m).toContain('aria-label="Open navigation"');
    expect(m).toMatch(/<span aria-hidden="true"[^>]*>☰<\/span>/);
    expect(m).toContain("min-width:28px");
    expect(m).not.toContain("aria-describedby"); // tooltip repeats the name, so it does not describe
  });
});
