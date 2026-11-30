"use client";

/** Part 51.001/.005 (2026-11-29): org-wide integrations console and the filtered team audit view. */
import * as React from "react";
import { FormEvent, useEffect, useState } from "react";
import {
  exportAudit, getOrgIntegrations, listAudit,
  type AuditFilters, type AuditRowDto, type OrgIntegrationsDto,
} from "./governanceApi";

const EXPORT_PAGES_MAX = 50; // ponytail: 50 x 1000 rows per click; the API's cursor continues past it

export function OrgIntegrationsView({ data }: { data: OrgIntegrationsDto }) {
  if (data.teams.length === 0) return <p>No teams are linked to this organization.</p>;
  return (
    <div data-testid="org-integrations">
      {data.teams.map((t) => {
        const none = !t.webhooks.length && !t.siemSinks.length && !t.runners.length && !t.githubWriteProjects.length;
        return (
          <section key={t.teamId} aria-label={`Integrations of team ${t.name}`}>
            <h3 style={{ margin: "12px 0 4px" }}>{t.name}</h3>
            {none && <p style={{ margin: 0 }}>No integrations.</p>}
            <ul style={{ margin: 0 }}>
              {t.webhooks.map((w) => (
                <li key={w.id}>Webhook to {w.host ?? "unknown host"} ({w.eventTypes.join(", ") || "no events"}){w.active ? "" : ", paused"}</li>
              ))}
              {t.siemSinks.map((s) => (
                <li key={s.id}>Security sink “{s.label}” to {s.host ?? "unknown host"}: {s.active ? s.state : "paused"}{s.lastError ? `, last error ${s.lastError}` : ""}</li>
              ))}
              {t.runners.map((r) => (
                <li key={r.id}>Runner {r.name}: {r.status}, confinement {r.confinement}, last seen {r.lastSeenAt ?? "never"}</li>
              ))}
              {t.githubWriteProjects.map((p) => <li key={p.id}>GitHub writes enabled on project {p.name}</li>)}
            </ul>
          </section>
        );
      })}
      <p style={{ color: "var(--muted)", fontSize: 12 }}>
        Read-only. Secrets and full addresses are never shown here; team admins change integrations in{" "}
        <a href="/settings/integrations">Integrations</a>.
      </p>
    </div>
  );
}

export function OrgIntegrationsPanel({ orgId, token }: { orgId: string; token: string }) {
  const [data, setData] = useState<OrgIntegrationsDto | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let live = true;
    getOrgIntegrations(orgId, token).then(
      (d) => live && (setData(d), setError("")),
      (e: Error) => live && setError(e.message),
    );
    return () => {
      live = false;
    };
  }, [orgId, token]);
  return (
    <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
      <h2>Integrations across the organization</h2>
      {error && <p role="alert">{error}</p>}
      {data && <OrgIntegrationsView data={data} />}
    </section>
  );
}

export function AuditTable({ rows }: { rows: AuditRowDto[] }) {
  if (rows.length === 0) return <p>No audit records match.</p>;
  return (
    <table style={{ fontSize: 13, borderCollapse: "collapse" }} data-testid="audit-table">
      <thead>
        <tr>{["When", "Action", "Actor", "Role", "Target"].map((h) => <th key={h} scope="col" style={{ textAlign: "left", paddingRight: 12 }}>{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.seq}>
            <td>{r.ts}</td>
            <td>{r.action}</td>
            <td>{r.actorName ?? (r.actorKind === "system" ? "System" : r.actorMemberId ?? "Not a member")}</td>
            <td>{r.actorRole ?? ""}</td>
            <td>{[r.targetType, r.targetId].filter(Boolean).join(" ")}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function AuditView({ token }: { token: string }) {
  const [filters, setFilters] = useState<AuditFilters>({});
  const [rows, setRows] = useState<AuditRowDto[]>([]);
  const [status, setStatus] = useState("");
  const load = (f: AuditFilters) =>
    listAudit(token, f).then((r) => (setRows(r.items), setStatus("")), (e: Error) => setStatus(e.message));
  useEffect(() => {
    void load({});
  }, [token]); // eslint-disable-line react-hooks/exhaustive-deps
  const onFilter = (e: FormEvent) => {
    e.preventDefault();
    void load(filters);
  };
  const onExport = async () => {
    setStatus("Exporting…");
    try {
      const items: unknown[] = [];
      let after = 0;
      for (let page = 0; page < EXPORT_PAGES_MAX; page++) {
        const r = await exportAudit(token, after);
        items.push(...r.items);
        if (!r.hasMore) break;
        after = r.nextCursor;
      }
      const url = URL.createObjectURL(new Blob([JSON.stringify(items, null, 1)], { type: "application/json" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = "audit-export.json";
      a.click();
      URL.revokeObjectURL(url);
      setStatus(`Exported ${items.length} records with their hash chain. The export is itself audited.`);
    } catch (e) {
      setStatus((e as Error).message);
    }
  };
  const field = (key: keyof AuditFilters, label: string) => (
    <label style={{ marginRight: 8 }}>
      {label}{" "}
      <input value={filters[key] ?? ""} onChange={(e) => setFilters({ ...filters, [key]: e.target.value })} />
    </label>
  );
  return (
    <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
      <h2>Team audit trail</h2>
      <p style={{ color: "var(--muted)", fontSize: 12 }}>Your current team only; team admins can read and export it.</p>
      <form onSubmit={onFilter} aria-label="Audit filters">
        {field("action", "Action starts with")}
        {field("actor", "Actor member id")}
        {field("targetId", "Target id")}
        <button type="submit">Filter</button>{" "}
        <button type="button" onClick={onExport}>Export all (JSON)</button>
      </form>
      {status && <p role="status">{status}</p>}
      <AuditTable rows={rows} />
    </section>
  );
}
