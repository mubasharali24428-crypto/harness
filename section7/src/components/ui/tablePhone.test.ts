// G1 — phone-width data tables. Two durable pins:
//   1. the shared ≤600px CSS overrides the 640px sideways-scroll table rule;
//   2. the Team roster's Role column is second, so the row's state is the
//      first thing after the name on a phone (rendered order, not CSS order).
import { describe, expect, it } from "vitest";
import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { MembersTable } from "../../../app/settings/team/tables";
import type { TeamMemberDto, TeamRole } from "../../../app/settings/team/teamApi";

const HERE = dirname(fileURLToPath(import.meta.url));
const section7 = join(HERE, "..", "..", "..");
const css = readFileSync(join(section7, "app", "globals.css"), "utf8");

const member: TeamMemberDto = {
  id: "mem-1",
  userId: "user-1",
  displayName: "Ada",
  email: "ada@example.dev",
  memberType: "human",
  role: "admin" as TeamRole,
  createdAt: "2026-01-01T00:00:00Z",
};

const noopActions = {
  onAskRemove: () => {},
  onCancelRemove: () => {},
  onConfirmRemove: () => {},
  onRoleChange: () => {},
};

function rendered() {
  return renderToStaticMarkup(
    React.createElement(MembersTable, {
      members: [member],
      isAdmin: true,
      busyUserId: null,
      pendingRemovalId: null,
      actions: noopActions,
    }),
  );
}

describe("G1: data tables at phone width", () => {
  it("turns off the 640px sideways scroll inside the ≤600px block", () => {
    const phone = css.slice(css.indexOf("@media (max-width: 600px)"));
    expect(phone).toMatch(/\.table-scroll\s*\{[^}]*overflow-x:\s*hidden/s);
    expect(phone).toMatch(/\.table-scroll table\s*\{[^}]*min-width:\s*0/s);
    expect(phone).toMatch(/\.table-scroll table\s*\{[^}]*table-layout:\s*fixed/s);
    // The base 640px rule must still exist for >600px viewports.
    expect(css).toMatch(/\.table-scroll table\s*\{[^}]*min-width:\s*640px/s);
  });

  it("keeps native table semantics (no display:block on table elements)", () => {
    const phone = css.slice(css.indexOf("@media (max-width: 600px)"));
    expect(phone).not.toMatch(/\.table-scroll (table|thead|tbody|tr|th|td)\s*\{[^}]*display:\s*(block|grid|flex)/s);
  });

  it("renders Role as the second column of the Team roster", () => {
    const html = rendered();
    const headers = [...html.matchAll(/<th[^>]*>([^<]+)<\/th>/g)].map((m) => m[1]);
    expect(headers).toEqual(["Name", "Role", "Email", "Type", "Actions"]);
    const role = html.indexOf('aria-label="Role for Ada"');
    const email = html.indexOf("ada@example.dev");
    expect(role).toBeGreaterThan(-1);
    expect(email).toBeGreaterThan(role);
  });

  it("wraps every settings table that can be wide in .table-scroll", () => {
    for (const rel of [
      "app/settings/notifications/prefsView.tsx",
      "app/settings/governance/page.tsx",
      "app/settings/team/tables.tsx",
      "app/settings/keys/page.tsx",
      "app/runs/runsTable.tsx",
    ]) {
      const src = readFileSync(join(section7, rel), "utf8");
      expect(src, rel).toMatch(/table-scroll/);
    }
  });
});
