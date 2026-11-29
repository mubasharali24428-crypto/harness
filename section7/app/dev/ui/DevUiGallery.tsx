"use client";

// E1 /dev/ui gallery: every primitive in every state. The theme toggle at the
// top switches the whole page, so each theme is checked for real (axe runs on
// both in e2e/dev-ui.e2e.ts). Controls here act (a toast says what happened);
// none is a dead button.

import * as React from "react";
import { ThemeToggle } from "@/components/ThemeToggle";
import {
  Badge,
  Button,
  Card,
  Checkbox,
  DropdownMenu,
  EmptyState,
  ErrorState,
  IconButton,
  Input,
  Kbd,
  LoadingState,
  Modal,
  Notice,
  Pill,
  Popover,
  Select,
  Sheet,
  Skeleton,
  StatusPill,
  Switch,
  TabNav,
  Table,
  Tabs,
  Textarea,
  Toaster,
  Tooltip,
  toast,
} from "@/components/ui";

const NEUTRALS = Array.from({ length: 13 }, (_, i) => i);
const ROLES = ["success", "warning", "danger", "info"] as const;

function Section({ id, title, children }: { id: string; title: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={`${id}-h`} className="grid grid-cols-[minmax(0,1fr)] gap-3 border-t border-border-soft py-5">
      <h2 id={`${id}-h`} className="m-0">
        {title}
      </h2>
      {children}
    </section>
  );
}

function Row({ children }: { children: React.ReactNode }) {
  return <div className="flex flex-wrap items-center gap-3">{children}</div>;
}

export function DevUiGallery() {
  const [on, setOn] = React.useState(true);
  const [off, setOff] = React.useState(false);
  const [sheet, setSheet] = React.useState<null | "right" | "bottom">(null);
  const [modal, setModal] = React.useState(false);
  const [tab, setTab] = React.useState("plan");
  const said = (what: string) => () => toast(`${what} — clicked.`);

  return (
    <main id="main-content" tabIndex={-1} className="mx-auto grid max-w-[960px] grid-cols-[minmax(0,1fr)] gap-2 p-4 text-text sm:p-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="grid gap-1">
          <h1 className="m-0">Design system</h1>
          <p className="m-0 text-sm text-muted">
            Every primitive in every state. Dev builds only; production returns 404. Switch the theme to check both.
          </p>
        </div>
        <ThemeToggle compact />
      </header>

      <Section id="tokens" title="Tokens">
        <div className="grid grid-cols-[repeat(auto-fill,minmax(64px,1fr))] gap-2" aria-label="Neutral scale 0 to 12">
          {NEUTRALS.map((i) => (
            <div key={i} className="grid gap-1 text-xs text-muted">
              <div className="h-10 rounded-sm border border-border" style={{ background: `var(--neutral-${i})` }} />
              <span>neutral-{i}</span>
            </div>
          ))}
        </div>
        <Row>
          <span className="rounded-sm bg-accent-strong px-3 py-1 text-sm text-on-accent">accent (solid)</span>
          <span className="text-sm text-accent">accent (ink)</span>
          {ROLES.map((r) => (
            <Badge key={r} tone={r}>
              {r}
            </Badge>
          ))}
        </Row>
        <div className="grid gap-1">
          <p className="m-0 text-xs">text-xs · 11 px · micro labels</p>
          <p className="m-0 text-sm">text-sm · 13 px · secondary text</p>
          <p className="m-0 text-md">text-md · 15 px · body</p>
          <p className="m-0 text-lg">text-lg · 20 px · headline</p>
          <p className="m-0 font-mono text-sm">font-mono · code, paths, terminal</p>
        </div>
      </Section>

      <Section id="buttons" title="Button and IconButton">
        <Row>
          <Button onClick={said("Secondary")}>Secondary</Button>
          <Button variant="primary" onClick={said("Primary")}>
            Primary
          </Button>
          <Button variant="danger" onClick={said("Danger")}>
            Delete
          </Button>
          <Button size="md" onClick={said("Medium")}>
            Medium
          </Button>
          <Button disabled title="Disabled: nothing to save yet.">
            Disabled
          </Button>
          <Button loading loadingText="Saving…">
            Save
          </Button>
          <IconButton label="Copy link" icon="⧉" onClick={said("Copy link")} />
          <IconButton label="Close" icon="×" variant="danger" onClick={said("Close")} />
        </Row>
      </Section>

      <Section id="fields" title="Input, Textarea, Select">
        <div className="grid gap-4 sm:grid-cols-2">
          <Input label="Team name" placeholder="e.g. Platform" hint="Shown on invites." />
          <Input label="Email" type="email" defaultValue="not-an-email" error="Enter an email address, like sam@example.com." />
          <Input label="Workspace id" defaultValue="read only" disabled hint="Set by your admin." />
          <Input label="Budget per run" type="number" required />
          <Textarea label="Reason" placeholder="Why does the agent need this path?" />
          <Textarea label="Policy note" error="Write at least one sentence." />
          <Select
            label="Role"
            placeholder="Choose a role"
            defaultValue=""
            options={[
              { value: "admin", label: "Admin" },
              { value: "engineer", label: "Engineer" },
              { value: "viewer", label: "Viewer" },
              { value: "guest", label: "Guest (portal only)", disabled: true },
            ]}
          />
          <Select label="Theme" disabled options={[{ value: "dark", label: "Dark" }]} hint="Disabled example." />
        </div>
      </Section>

      <Section id="choice" title="Checkbox and Switch">
        <div className="grid gap-3 sm:grid-cols-2">
          <Checkbox label="Email me a daily digest" description="One message a day, never per event." />
          <Checkbox label="Checked" defaultChecked />
          <Checkbox label="Some rows selected" indeterminate />
          <Checkbox label="Disabled" disabled />
          <Switch checked={on} onCheckedChange={setOn} label="Verification first" />
          <Switch checked={off} onCheckedChange={setOff} label="Weekly report" />
          <Switch
            checked
            onCheckedChange={() => {}}
            label="Explicit approval (locked)"
            disabled
            disabledReason="Every approval is explicit (D-U4); this cannot be turned off."
          />
        </div>
      </Section>

      <Section id="tabs" title="Tabs and TabNav">
        <Tabs
          label="Run detail"
          value={tab}
          onValueChange={setTab}
          items={[
            { id: "plan", label: "Plan", panel: <p className="m-0 text-sm">Plan panel. ←/→ moves between tabs.</p> },
            { id: "diff", label: "Diff", panel: <p className="m-0 text-sm">Diff panel.</p> },
            { id: "cost", label: "Cost", panel: <p className="m-0 text-sm">Cost panel.</p> },
            { id: "locked", label: "Evidence", panel: null, disabled: true },
          ]}
        />
        <TabNav
          label="Example sections"
          current="/dev/ui"
          links={[
            { href: "/dev/ui", label: "Design system" },
            { href: "/dev/ui#fields", label: "Fields" },
            { href: "/dev/ui#tabs", label: "Tabs" },
          ]}
        />
      </Section>

      <Section id="floating" title="Tooltip, Popover, DropdownMenu">
        <Row>
          <Tooltip content="Opens the run in the right pane">
            <button type="button" className="btn" onClick={said("Tooltip trigger")}>
              Hover or focus me
            </button>
          </Tooltip>
          <Popover label="Filter runs" trigger="Filters">
            <div className="grid gap-3">
              <Checkbox label="Needs you" defaultChecked />
              <Checkbox label="Working" />
              <Button variant="primary" onClick={said("Apply filters")}>
                Apply
              </Button>
            </div>
          </Popover>
          <DropdownMenu
            label="Run actions"
            trigger="Actions"
            items={[
              { id: "pause", label: "Pause", onSelect: said("Pause"), shortcut: "P" },
              { id: "checkpoint", label: "Checkpoint", onSelect: said("Checkpoint") },
              { id: "retry", label: "Retry", onSelect: said("Retry"), disabled: true, disabledReason: "Only a stopped run can be retried." },
              { id: "stop", label: "Stop run", onSelect: said("Stop"), danger: true },
            ]}
          />
        </Row>
      </Section>

      <Section id="overlays" title="Sheet, Modal, Toast">
        <Row>
          <Button onClick={() => setSheet("right")}>Open right sheet</Button>
          <Button onClick={() => setSheet("bottom")}>Open bottom sheet (phone)</Button>
          <Button onClick={() => setModal(true)}>Open modal</Button>
          <Button onClick={() => toast("Key revoked.", "success")}>Success toast</Button>
          <Button onClick={() => toast("Saved.")}>Info toast</Button>
          <Button variant="danger" onClick={() => toast("The run list didn’t load.", "danger")}>
            Error toast
          </Button>
        </Row>
        <Sheet
          open={sheet !== null}
          side={sheet ?? "right"}
          onOpenChange={(o) => !o && setSheet(null)}
          title="Changes"
          description="3 files changed"
        >
          <p className="m-0 text-sm">Sheet body. Esc, the backdrop or Close dismisses it and focus returns.</p>
        </Sheet>
        <Modal open={modal} onClose={() => setModal(false)} title="Remove member?">
          <p className="mt-0 text-sm">They lose access to this team’s runs.</p>
          <Row>
            <Button onClick={() => setModal(false)}>Cancel</Button>
            <Button
              variant="danger"
              onClick={() => {
                setModal(false);
                toast("Member removed.", "success");
              }}
            >
              Remove
            </Button>
          </Row>
        </Modal>
      </Section>

      <Section id="display" title="Badge, Pill, Kbd, Skeleton">
        <Row>
          <Badge>viewer</Badge>
          <Badge tone="accent">admin</Badge>
          <Badge tone="success">passed</Badge>
          <Badge tone="warning">estimate</Badge>
          <Badge tone="danger">denied</Badge>
          <Badge tone="info">replay</Badge>
          <Pill tone="green">done</Pill>
          <StatusPill status="blocked">Blocked</StatusPill>
          <Pill tone="blue" onClick={said("30 days")} active>
            30 days
          </Pill>
          <Pill tone="blue" onClick={said("7 days")}>
            7 days
          </Pill>
          <span className="text-sm text-muted">
            Open the palette with <Kbd label="Command K">⌘K</Kbd>
          </span>
        </Row>
        <div className="grid max-w-80 gap-2">
          <Skeleton />
          <Skeleton width="70%" />
        </div>
      </Section>

      <Section id="states" title="Loading, empty, error, notice">
        <div className="grid gap-3 sm:grid-cols-2">
          <LoadingState label="Loading runs…" rows={2} />
          <EmptyState
            title="No runs yet"
            body="Describe a goal to start the first run."
            action={<Button variant="primary" onClick={said("New run")}>New run</Button>}
          />
          <ErrorState message="The server did not answer. Check your connection." onRetry={said("Retry")} />
          <div className="grid gap-2">
            <Notice tone="info" role="status">
              Estimates are labelled “estimate”.
            </Notice>
            <Notice tone="success" role="status">
              Plan approved.
            </Notice>
            <Notice tone="warning" role="status">
              This is a REPLAY.
            </Notice>
            <Notice tone="danger">The key could not be revoked.</Notice>
          </div>
        </div>
      </Section>

      <Section id="surfaces" title="Card and Table">
        <Card title="Card">
          <Table caption="Example members">
            <thead>
              <tr>
                <th scope="col">Name</th>
                <th scope="col">Role</th>
                <th scope="col">Last active</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Sam</td>
                <td>
                  <Badge tone="accent">admin</Badge>
                </td>
                <td className="text-muted">unknown (not recorded)</td>
              </tr>
            </tbody>
          </Table>
        </Card>
      </Section>

      <Toaster />
    </main>
  );
}
