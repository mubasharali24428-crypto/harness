"use client";

// M10-A3 — /dashboard/cost: live spend dashboard over Section 3's
// GET /api/v1/models/spend?teamId=&sinceDays= (wave 9 cost ledger).
// M12-G6 honesty pass: 7/30/90 preset chips drive sinceDays; a metering
// explainer distinguishes zero-because-nothing-ran from zero-because-unwired
// (503 LEDGER_UNAVAILABLE, or any zero we cannot attribute to real activity);
// and the by-day series exports as CSV via a client-side blob download.
// No chart libraries — pure CSS/SVG. No crashes on honest failure modes.
//
// M14-W4 DS lane migration: page-local card/chip/table/button styles replaced
// by the shared primitives in @/components/ui (Pill chips, Button, Card,
// Table). Pixel-parity intent — same faces, token-sourced. All data-testids
// and roles preserved for the existing suites and e2e journey.

import { useCallback, useEffect, useMemo, useState } from "react";
import AppShell from "@/components/AppShell";
import { BlindApprovalTile } from "../BlindApprovalTile";
import { loadSession } from "@/lib/auth";
// M13-G5b (raw-14): team name for the export filename comes from the shared
// projects client (ProjectDto carries teamName).
import { listProjects } from "@/lib/api";
import { ApiError } from "@/lib/api";
import { Button, Card, Pill, Table, cardTitleStyle, cellStyle } from "@/components/ui";
import { cssVar } from "@/components/tokens";
import {
  COST_DOCS_URL,
  SpendSummary,
  classifySpendView,
  downloadSpendCsv,
  fetchSpend,
  formatTokens,
  formatUsd,
  modelLabel,
} from "./costApi";

const RANGES = [7, 30, 90] as const;
type RangeDays = (typeof RANGES)[number];


export default function CostDashboardPage() {
  const [rangeDays, setRangeDays] = useState<RangeDays>(30);
  const [summary, setSummary] = useState<SpendSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [text, setText] = useState<string | null>(null);
  // M13-G5b (raw-14): team name for the CSV export filename. The session
  // principal carries only the teamId, so the name comes from the projects
  // endpoint's teamName field; blank/absent degrades to the "team" marker.
  const [teamName, setTeamName] = useState<string>("");
  // Distinguishes the endpoint's honest 503 LEDGER_UNAVAILABLE ("cost metering
  // is not wired in this deployment") from any other failure.
  const [unwired, setUnwired] = useState(false);

  const load = useCallback(async (days: RangeDays) => {
    const session = loadSession();
    if (!session) {
      setUnwired(false);
      setText("Not signed in — log in first.");
      setLoading(false);
      return;
    }
    setLoading(true);
    setText(null);
    setUnwired(false);
    try {
      const data = await fetchSpend(
        { teamId: session.principal.teamId, sinceDays: days },
        session.token,
      );
      setSummary(data);
      // M13-G5b (raw-14): best-effort team-name lookup for the export file
      // name — a failure here must never take the dashboard down.
      listProjects(session.token)
        .then((items) => setTeamName(items.find((p) => p.id === session.principal.teamId)?.name ?? ""))
        .catch(() => {});
    } catch (e) {
      setSummary(null);
      if (e instanceof ApiError && e.status === 503) {
        setUnwired(true); // explanatory notice below; not an error banner
        setText(null);
      } else {
        setText(String((e as Error)?.message ?? e));
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load(rangeDays);
  }, [load, rangeDays]);

  const maxModelCost = useMemo(() => {
    if (!summary || summary.byModel.length === 0) return 0;
    return Math.max(...summary.byModel.map((m) => m.costUsd), 0);
  }, [summary]);

  const sparkline = useMemo(() => {
    // Pure-SVG polyline over the byDay series; x/y are fractions of the
    // viewBox so it scales with its container. A zero-height series renders
    // as a flat baseline rather than NaN coordinates.
    if (!summary) return null;
    const pts = summary.byDay;
    if (pts.length === 0) return null;
    const maxCost = Math.max(...pts.map((d) => d.costUsd));
    const w = 100;
    const h = 28;
    const stepX = pts.length > 1 ? w / (pts.length - 1) : 0;
    const points = pts
      .map((d, i) => {
        const x = i * stepX;
        const y = maxCost > 0 ? h - (d.costUsd / maxCost) * (h - 2) - 1 : h - 1;
        return `${x.toFixed(2)},${y.toFixed(2)}`;
      })
      .join(" ");
    const last = pts[pts.length - 1];
    return { points, viewBox: `0 0 ${w} ${h}`, last };
  }, [summary]);

  // H-011: which flavor of "no numbers" are we looking at?
  //  - "unwired": 503 LEDGER_UNAVAILABLE — metering is off; show the explainer.
  //  - "no-recorded-activity": HTTP 200 from a connected ledger with zeroed
  //    totals — activity was genuinely not recorded; page shows a plain
  //    nothing-ran line plus the explainer (recording may bypass some runs).
  //  - "data": non-zero summary — render cards/bars/sparkline/table.
  //  - "pending": first load or fetch error — page renders loading/alert.
  const view = classifySpendView(summary, unwired, text !== null);

  const hasData = view === "data";

  const byDayRows = summary?.byDay ?? [];
  const canExport = !loading && text === null && byDayRows.length > 0;
  const exportDisabledReason =
    loading || text !== null
      ? "Spend data has not loaded yet."
      : "Nothing to export — no daily spend rows recorded in this period.";

  return (
    <AppShell active="/dashboard/cost">
      <h1>Cost</h1>
      <BlindApprovalTile />

      {/* M12-G6: 7/30/90 preset chips — each drives fetchSpend's sinceDays.
          Rendered as interactive Pills (real toggle buttons, aria-pressed). */}
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
        <span style={{ color: "var(--muted)" }}>Period</span>
        <div
          role="group"
          aria-label="Spend period"
          data-testid="cost-range-chips"
          style={{ display: "flex", gap: 6 }}
        >
          {RANGES.map((d) => (
            <Pill
              key={d}
              tone="blue"
              testId={`cost-range-${d}`}
              active={rangeDays === d}
              onClick={() => setRangeDays(d)}
            >
              {d}d
            </Pill>
          ))}
        </div>
        <span aria-live="polite" style={{ color: "var(--muted)", fontSize: 12 }}>
          Last {rangeDays} days
        </span>
        {loading && (
          <span role="status" style={{ color: "var(--muted)" }}>
            Loading…
          </span>
        )}
      </div>

      {/* H-011 explainer — shown whenever the dashboard cannot show truthful
          numbers: the endpoint said LEDGER_UNAVAILABLE (metering not wired),
          or the period came back all zeros (nothing recorded — which may mean
          metering never reached agent runs in the first place). */}
      {(view === "unwired" || view === "no-recorded-activity") && (
        <Card
          as="div"
          testId="metering-explainer"
          role="status"
          style={{
            marginBottom: 16,
            lineHeight: 1.6,
            borderColor: cssVar("yellow"),
          }}
        >
          <strong style={{ color: cssVar("yellow") }}>Metering isn&apos;t connected to agent runs yet</strong>{" "}
          — costs will appear here once wired.
          <br />
          <span style={{ color: "var(--muted)", fontSize: 13 }}>
            {view === "unwired"
              ? "This deployment has no cost-ledger database connected, so spend cannot be measured. Model calls still work — they just run unmetered."
              : "No usage was recorded for this period yet. Model calls work, but nothing has been metered — spend rows appear here after the first metered run."}
          </span>
          <br />
          <a href={COST_DOCS_URL} target="_blank" rel="noreferrer" style={{ color: cssVar("accent") }}>
            Status &amp; docs reference ↗
          </a>
        </Card>
      )}

      {text !== null && (
        <p role="alert" style={{ color: "var(--red)" }}>
          {text}
        </p>
      )}

      {/* Wired ledger, genuinely nothing recorded in this period — keep the
          plain line too so both truths are visible at once. */}
      {view === "no-recorded-activity" && (
        <p style={{ color: "var(--muted)" }}>No spend recorded in this period.</p>
      )}

      {hasData && summary !== null && (
        <>
          {/* One headline number; tokens are detail under it. */}
          <p className="cost-headline" data-testid="cost-headline">
            <strong>{formatUsd(summary.totals.costUsd)}</strong>
            <span>
              spent in the last {rangeDays} days · {formatTokens(summary.totals.inputTokens)} input tokens ·{" "}
              {formatTokens(summary.totals.outputTokens)} output tokens
            </span>
          </p>

          {summary.byRun && summary.byRun.length > 0 ? (
            <Card title="By run" aria-label="Spend by run" style={{ marginTop: 16 }} testId="cost-by-run">
              <Table caption="Spend by run">
                <thead>
                  <tr>
                    <th style={cellStyle}>Run</th>
                    <th style={cellStyle}>Goal</th>
                    <th style={cellStyle}>Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.byRun.map((r) => (
                    <tr key={r.runId}>
                      <td style={cellStyle}>
                        <code>{r.runId}</code>
                      </td>
                      <td style={cellStyle}>{r.goal ?? "—"}</td>
                      <td style={cellStyle}>{formatUsd(r.costUsd)}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </Card>
          ) : null}

          {summary.byModel.length > 0 && (
          <Card title="By model" aria-label="Spend by model" style={{ marginTop: 16 }}>
            <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
              {summary.byModel.map((m) => {
                // Bar width = % of the most expensive model in the period.
                const pct =
                  maxModelCost > 0
                    ? Math.max(2, Math.round((m.costUsd / maxModelCost) * 100))
                    : 0;
                return (
                  <li key={m.model} style={{ marginBottom: 10 }}>
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: 12,
                        marginBottom: 3,
                      }}
                    >
                      <span
                        title={m.model}
                        style={{
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                          maxWidth: "70%",
                        }}
                      >
                        {modelLabel(m.model)}
                      </span>
                      <span style={{ color: "var(--muted)", flexShrink: 0 }}>
                        {formatUsd(m.costUsd)}
                      </span>
                    </div>
                    {/* Pure CSS bar — no chart library. */}
                    <div
                      role="img"
                      aria-label={`${modelLabel(m.model)}: ${formatUsd(m.costUsd)} (${formatTokens(m.tokens)} tokens)`}
                      style={{
                        height: 6,
                        background: cssVar("accent"),
                        width: `${pct}%`,
                        borderRadius: 3,
                      }}
                    />
                  </li>
                );
              })}
            </ul>
          </Card>
          )}

          <Card aria-label="Spend by day" style={{ marginTop: 16 }}>
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 12,
              }}
            >
              <h2 style={{ ...cardTitleStyle, marginBottom: 0 }}>By day</h2>
              {/* M12-G6: client-side CSV export of the byDay series. Disabled
                  (with the reason below) while there is nothing to export —
                  never downloads an empty file. */}
              <Button
                variant="accent"
                size="sm"
                testId="export-csv"
                disabled={!canExport}
                onClick={() => canExport && downloadSpendCsv(byDayRows, teamName)}
                style={{ cursor: canExport ? "pointer" : "not-allowed", opacity: canExport ? 1 : 0.55 }}
              >
                Export CSV
              </Button>
            </div>
            {!canExport && (
              <p style={{ color: "var(--muted)", fontSize: 12, margin: "6px 0 0" }}>
                {exportDisabledReason}
              </p>
            )}
            {sparkline ? (
              <svg
                viewBox={sparkline.viewBox}
                preserveAspectRatio="none"
                role="img"
                aria-label={`Daily spend, latest ${formatUsd(sparkline.last.costUsd)} on ${sparkline.last.day}`}
                style={{ width: "100%", height: 56, display: "block", marginTop: 10 }}
              >
                <polyline
                  fill="none"
                  stroke="var(--accent)"
                  strokeWidth={1}
                  vectorEffect="non-scaling-stroke"
                  points={sparkline.points}
                />
              </svg>
            ) : (
              <span style={{ color: "var(--muted)" }}>No daily breakdown available.</span>
            )}
            <Table caption="Daily spend" style={{ marginTop: 10 }}>
              <thead>
                <tr>
                  <th style={cellStyle}>Day</th>
                  <th style={cellStyle}>Cost</th>
                </tr>
              </thead>
              <tbody>
                {byDayRows.map((d) => (
                  <tr key={d.day}>
                    <td style={cellStyle}>{d.day}</td>
                    <td style={cellStyle}>{formatUsd(d.costUsd)}</td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        </>
      )}
    </AppShell>
  );
}
