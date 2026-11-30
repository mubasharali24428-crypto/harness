# Runbook — Support diagnostics, incident evidence, support-to-gap loop, pre-rollout review (part 55)

Written 2026-11-29. It ties existing, tested mechanisms into one support procedure; it adds no new data access.
Related: `incident-response.md` (severities, first hour), `ops.md` (stuck runs), `pilot.md` (feedback records, staged rollout),
`alerting.md`, `slo-and-capacity.md`, `cost-latency-dashboard.md`.

## 1. Scoped diagnostics (55.005)

Support never reads another team's data through the database. Diagnostics come only through routes that enforce the
caller's team, so a support request is answered with what the **customer's own team** can already see:

| Need | Source | Tenant boundary |
|---|---|---|
| What state is run X in, what happened, what did it cost | `GET /api/v1/runs/{runId}` (orchestrator): state, lifecycle, `steps` as `{seq, type, ts}` with clamped, secret-scrubbed facts, `costUsd`, `estimatedCostUsd`, budget flags, routing | team-scoped read; a foreign or unknown run answers the identical 404 (`test_authz_failclosed.py::test_unknown_run_id_stays_no_oracle_404`, `test_execution.py::test_foreign_and_unknown_runs_answer_the_same_404_on_every_route`) |
| Who did what, and was the record tampered with | `GET /api/v1/audit/pack` (identity): team audit trail, collaboration history, hash-chain verdict | caller's team only (no team parameter), admin + step-up, generating it is audited (`test_audit_pack.py`) |
| Why a request failed | the `X-Request-ID` the user saw (every response carries one, `test_request_id_echoed_and_minted`); the operator greps the JSON access log for that id | the log line carries an anonymised user, not a name (`test_access_log_single_json_line_with_anonymized_user`) |
| A case that needs cross-team access | emergency access (`docs/permissions.md`): requested with a reason, approved by a different org administrator with step-up, time-boxed, audited `emergency.granted/used/revoked/expired` | never standing access |

Procedure: the customer's team admin sends the run id, the request id and, if needed, the audit pack. Support works from
those. The run read is content-free by contract: it does not return the goal, prompts, final response or file contents
(pinned by `section4/tests/unit/test_support_runbook.py`). If support needs content, the customer chooses what to share.

## 2. Incident evidence without excess private content (55.007)

Capture what `incident-response.md` section 5 lists (logs, audit export, workspace of the affected run, image digests,
alert timeline, revisions) into the private incident location, and then:

1. Prefer identifiers over content: run ids, request ids, error codes, event types and sequence numbers, audit row hashes.
2. Copy a run's workspace or prompts only when the incident cannot be reproduced without them, and say why in the ledger row.
3. Scrub before sharing outside the incident owner: secret-shaped values, emails, tokens (the same rule as `audit` scrubbing).
4. When the incident closes, delete the raw copies (container logs, workspace copies, screenshots with user content). The
   incident ledger row keeps the summary, the ids, and the paths and SHA-256 of what was deleted, so the record stays
   reproducible from the system of record (audit chain, event store) without keeping private content twice.
5. Held data (run retention holds) is never deleted by this step; the hold governs it.

## 3. Support issue to product gap (55.009)

Every support request, pilot feedback "no" (`pilot.md` section 4) and incident gets one line in the incident ledger with:

- the capability-matrix row it touches (`docs/briefs/capability-matrix.md`, two-digit part number);
- whether the behaviour was already documented as a limit in that row (known) or not (new gap);
- for a new gap: the acceptance criterion that would have caught it, added to the row's evidence or to the part's test
  file as a failing or `xfail` test before the fix lands, and a note in the row text. A gap closes only when that test passes.

Weekly, the operator reads the ledger lines with the matrix open; a row that gained a new gap cannot stay `verified`
without its new criterion passing.

## 4. Cost, performance and incident trends before broad rollout (55.010)

Before any stage widening in `pilot.md` section 5a, in addition to that gate, the operator reviews and records in the
stage note:

| Trend | Where | Holds the stage if |
|---|---|---|
| Cost | `deploy/observability/dashboards/harness-cost-latency.json` (spend vs cap, cost per call), `GET /api/v1/models/spend` | a team's month-to-date spend is rising faster than its cap allows, or cost per call moved by more than the operator's stated tolerance without a known cause |
| Performance | `harness-overview.json` (p95 latency, 5xx ratio, run backlog, event lag), `slo-and-capacity.md` targets | any SLO objective alert fired in the period, or p95 regressed against the previous stage |
| Incidents | the incident ledger and section 3 lines | an S1/S2 incident is open, or a new gap from section 3 has no passing criterion |

The review is a human decision with dated inputs; "no data" is recorded as no data, not as a pass.
