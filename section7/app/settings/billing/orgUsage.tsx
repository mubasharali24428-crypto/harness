"use client";

/** Part 57.002/.007: organization spend this month, for org owners and billing admins. */
import * as React from "react";
import { useEffect, useState } from "react";
import { listOrganizations } from "../governance/governanceApi";
import { formatCostUsdExact } from "../../runs/runsApi";
import { getOrgUsage, type OrgUsageDto } from "./billingApi";

const MANAGER_ROLES = new Set(["owner", "billing_admin"]);

function Rows({ caption, rows }: { caption: string; rows: [string, number][] }) {
  return (
    <table style={{ fontSize: 13, marginTop: 8, borderCollapse: "collapse" }}>
      <caption style={{ textAlign: "left", fontWeight: 600 }}>{caption}</caption>
      <tbody>
        {rows.map(([label, usd]) => (
          <tr key={label}>
            <th scope="row" style={{ textAlign: "left", fontWeight: 400, paddingRight: 16 }}>{label}</th>
            <td>{formatCostUsdExact(usd)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function OrgUsageView({ name, usage }: { name: string; usage: OrgUsageDto }) {
  return (
    <section aria-label={`Organization spend: ${name}`} data-testid="org-usage">
      <h3 style={{ margin: "12px 0 4px" }}>{name}: {formatCostUsdExact(usage.totalUsd)} this month</h3>
      <p style={{ color: "var(--muted)", fontSize: 12, margin: 0 }}>
        {usage.runCount} runs. Same ledger and month window as the budget limit; runs in progress
        count their estimate until they finish.
      </p>
      <Rows caption="By team" rows={usage.byTeam.map((t) => [t.name, t.usd])} />
      <Rows caption="By workspace" rows={usage.byWorkspace.map((w) => [w.workspaceId ?? "No workspace", w.usd])} />
      <Rows caption="By agent role" rows={usage.byAgentRole.map((r) => [r.agentRole, r.usd])} />
      <Rows caption="Most expensive runs" rows={usage.topRuns.slice(0, 10).map((r) => [r.runId, r.usd])} />
    </section>
  );
}

export default function OrgUsagePanel({ token }: { token: string }) {
  const [items, setItems] = useState<{ name: string; usage: OrgUsageDto }[]>([]);
  useEffect(() => {
    let live = true;
    (async () => {
      try {
        const { items: orgs } = await listOrganizations(token);
        const managed = orgs.filter((o) => MANAGER_ROLES.has(o.role));
        const loaded = await Promise.all(
          managed.map(async (o) => ({ name: o.name, usage: await getOrgUsage(o.id, token) })),
        );
        if (live) setItems(loaded);
      } catch {
        if (live) setItems([]); // no org, or no billing role: nothing to show
      }
    })();
    return () => {
      live = false;
    };
  }, [token]);
  if (items.length === 0) return null;
  return (
    <section className="card" style={{ maxWidth: 760, marginBottom: 20 }}>
      <h2>Organization spend</h2>
      {items.map((i) => <OrgUsageView key={i.usage.orgId} {...i} />)}
    </section>
  );
}
