# Part 57: in-flight engine spend held in the ledger (2026-11-29)

**State before:** `partial`. **After:** `verified` (directive map below, strict bar).
**Named limit closed:** "in-flight engine spend is estimate-based". Before this change an engine attempt's spend reached
`cost_ledger` only when the attempt settled, so while it ran every reader of month-to-date spend saw nothing of it: the
Section 4 gate (`budget.check_budget`), the Section 3 guard (`budget_guard.RESERVE_SQL`), the spend views and the dashboards.
A second run could start against headroom the first was already spending.

## What changed

- `section4/src/harness_orchestrator/run_metering.py`: `hold_inflight_spend` writes one `cost_ledger` row with
  `agent_role = 'inflight_hold'`, zero tokens and `cost_usd` = the plan's `estimatedCostUsd` (the figure the start gate
  already projects with). An earlier hold for the same run is replaced, never stacked. `record_run_cost` now deletes the
  run's holds in a `finally`, after booking the actual usage, so the run is never counted as zero in between.
- `section4/src/harness_orchestrator/service.py`: the hold is written as the first statement of the engine attempt's
  `try` block; every exit of that block (completion, timeout, exception, cancel, pause, guard stop, staging failure,
  non-completed status) already called `record_run_cost`.
- The frozen `cost_ledger` schema is unchanged (`agent_role` is `VARCHAR(20)` with no CHECK). No route, contract or migration changed.
- The daily rollup (`deploy/runners/cost_rollup.py`) recomputes closed days from `cost_ledger`, so a deleted hold self-heals there.

## Directive map (57.001-010), re-audited and closed 2026-11-29

| # | Directive | Result | Evidence (dated run) |
|---|---|---|---|
| 001 | Decide paid, internal or usage-metered before billing | Implemented (decision) | Owner direction 2026-10-19: internal pilot with local quotas, Stripe out of scope (`docs/billing-and-quotas.md` opening, `evidence/s7/part57.md` boundary). The old "live paid behaviour unverified" note is the out-of-scope paid path, not an open decision |
| 002 | Usage by organization, workspace, run and agent | Implemented 2026-11-29 | `GET /api/v1/orgs/{org_id}/usage`: month-to-date spend by team, workspace, agent role and top runs, from the gate's ledger join and month window. `test_org_usage_breaks_spend_down_for_billing_managers_only` (SQLite, mutation-checked: dropping the org filter gives `102.5 == 2.5`; letting members in gives `200 == 404`), `test_org_usage_on_real_postgres` (PostgreSQL 18) |
| 003 | Configurable limits for concurrent runs and provider consumption | Implemented | Concurrency and monthly cap (Session 7); in-flight engine spend now counted (this file, above) |
| 004 | Clear budget estimates before expensive or long-running execution | Implemented 2026-11-29 | The plan gate shows the plan's estimated cost above Approve, or says there is none (`planGate.tsx`, `planGate.test.tsx` 22 passed); the run page shows estimate against actual |
| 005 | Administrators set alerts and hard limits | Implemented | Hard cap, concurrency, warning threshold set in the billing UI; warning / exhausted / plan-limit notifications (`test_budget_warning_delivery.py`, `test_budget_delivery_live_pg.py` 10 passed 2026-11-29). Limit: an org manager with no seat in any org team gets no inbox row (they can now see spend in the org usage panel) |
| 006 | Quota exhaustion keeps run state and audit history | Implemented | Session 7 map; gates refuse before execution, history retained |
| 007 | Usage attribution understandable to org administrators | Implemented 2026-11-29 | Billing page "Organization spend" panel for org owners and billing admins: total, by team, by workspace, by agent role, most expensive runs, with the window stated (`orgUsage.tsx`, `orgUsage.test.tsx`) |
| 008 | Protect billing data; billing permissions separate from run permissions | Implemented 2026-11-29 | `test_billing_permission_is_separate_from_run_permission`: an org billing admin who is a team viewer sets limits (200) without run permission; a team admin who is a plain org member is refused (403) yet can run. Role matrix `test_every_role_default_is_subset_of_permissions`. Org usage is 404 to non-managers |
| 009 | Refunds, failed provider calls, reconciliation | Out of scope (owner direction) | No paid provider; failed engine calls bill only transcript-proven usage (`record_run_cost(allow_estimate=False)`); hold/booking reconciliation above |
| 010 | Keep billing scope out of the pilot unless evidence requires it | Implemented | No live charge path enabled |

Every directive is implemented or out of scope by owner direction, so the strict bar holds.

## Commands and results

```
cd section4 && .venv/bin/python -m pytest tests/unit/test_run_metering.py -q
17 passed in 2.23s

cd section4 && HARNESS_TEST_PG=1 HARNESS_DATABASE_URL=postgresql+asyncpg://harness:harness@127.0.0.1:5499/harness \
  .venv/bin/python -m pytest tests/unit/test_budget_delivery_live_pg.py -q
10 passed in 8.26s          # PostgreSQL 18, full migration chain, throwaway database dropped after
```

Full Section 4 suite: see "Full suites" in `README.md` of this folder.

## Invariant tests

- `section4/tests/unit/test_run_metering.py::test_inflight_hold_counts_against_the_cap_and_settles_to_the_booking`:
  the stub engine, running in its worker thread, reads the ledger and calls the real `check_budget` for a second run
  (cap 0.10, next-call estimate 0.05). In flight: exactly one `inflight_hold` row of 0.05, the gate reports `spentUsd`
  0.05 and **refuses** the second run (with no hold it saw $0 and allowed it). After settle: only the `primary` row
  remains, and the gate's spend equals the booked row equals `PricingEngine.calculate_cost(...)` = 0.003088 (no double
  count, no drift).
- `...::test_inflight_hold_is_released_when_the_engine_fails`: an engine exception with no usage leaves no ledger row.
- `section4/tests/unit/test_budget_delivery_live_pg.py::test_an_inflight_hold_counts_on_postgres_and_settles_to_the_booking`:
  the same on PostgreSQL, plus a repeated hold is replaced rather than stacked.

Fails if the behaviour breaks (run 2026-11-29, then restored):
- hold call replaced by `pass` -> `AssertionError: assert [] == [('inflight_h...imal('0.05'))]`
- release in `record_run_cost` replaced by `pass` -> `AssertionError: hold must be swapped for the booking`

## Residual limits (also in `docs/billing-and-quotas.md`)

- The hold is the plan estimate, not live usage: the runtime emits no usage mid-run (measured 2026-10-29), so a run
  that spends more than its estimate is still only known at settle.
- Gate check and hold write are two steps: two starts in the same instant can both pass.
- A hold whose worker died stays until that run is resumed and settles; an orphan never resumed keeps it
  (over-counts, never under-counts).
- Spend views list an `inflight_hold` row while a run is in flight.

## Docs updated

`docs/billing-and-quotas.md` (budget truth and enforcement). Matrix row 57 text updated, state `partial`.

## NEEDS-OWNER / NEEDS-REVIEWER-RUN

None. New route `GET /api/v1/orgs/{org_id}/usage` was recorded in `scripts/sdk-gen/specs/identity.openapi.json` (+42 lines, route only) and both SDKs (`org_usage`); `scripts/spec_drift.py` clean.
