# Part 26: integration, directive map and fresh run (2026-11-29)

**After:** `verified` (directive map below, strict bar).
**State before:** `implemented` ("real engine via `--real`; no key configured"). That limit was stale: `--real` passed on 2026-10-25.
**Owner decision (2026-11-29, in chat):** the fresh run is `run_smoke.py --otp` (stand-in engine, $0); the real-engine leg is
the 2026-10-25 `--real` result. No key was used in this session.

## Directive map (26.001-010)

| # | Directive | Result | Evidence (dated run) |
|---|---|---|---|
| 001 | Reserve a session for full-stack integration and hardening | Implemented | Integration sessions 2 and 4 (`evidence/s2/lane-a.md`…`lane-d.md`, `acceptance-core-flow.md`); this session's re-run below |
| 002 | Review diffs, resolve contract inconsistencies | Implemented | `scripts/spec_drift.py` run 2026-11-29: "orchestrator specs and UI calls match the router", exit 0; `test_collab_contract.py` in the section4 suite (2465 passed 2026-11-29) |
| 003 | Run verification commands and record results | Implemented | 2026-11-29: section1 1307 passed / 65 skipped; section4 2465 passed (`README.md` section 4 of this folder) |
| 004 | Exercise the pilot flow in a deployed-like configuration | Implemented | Fresh 2026-11-29 `run_smoke.py --otp` (below): fresh PostgreSQL 18, real OTP sign-in with ownership enforced, two browser contexts, create → join → redirect → handoff → approve/apply → stop, 0 console/network errors. Real engine leg 2026-10-25 `--real` (`evidence/pilot-prep/real-result.json`: `deepseek/deepseek-v4.1-flash`, model-created file, 1 ledger row $0.000046, confinement off) |
| 005 | Check migrations, environment settings, secrets handling, rollback | Implemented | Migrations: the smoke migrates a fresh PG18 from 0001; `test_upgrade_rehearsal_pg.py` (row 59). Rollback: N-1↔N image+schema rehearsal 17/17 (`evidence/s12/part59.md`). Env: `test_every_backend_service_inherits_the_pricing_and_budget_knobs` (now also `HARNESS_DEPLOYMENT_REGION`). Secrets: master-key fail-fast and secret scrubbing tests in the section1 suite; the smoke never prints keys |
| 006 | Re-run cancellation, isolation, approval, audit acceptance scenarios | Implemented | The fresh smoke covers approval/apply, a changed proposal re-requiring approval, stop, cross-run isolation and refresh/reconnect; lifecycle/cancel and isolation suites and `test_audit_chain*` ran in the 2026-11-29 section1/section4 suites |
| 007 | Operational logs and health indicators are actionable | Implemented | `scripts/test-alerts.sh` 2026-11-29: 19 rules, unit tests SUCCESS; dashboards imported and looked at 2026-11-29 (`part55.md`); request-id and JSON access-log tests (`test_deploy_observability.py`, 29 passed) |
| 008 | Documentation matches shipped behaviour | Implemented | `section4/tests/unit/test_program_docs.py` (doc law) run 2026-11-29; docs changed this session updated with their limits |
| 009 | Do not claim readiness while a critical risk is uncontained | Implemented | Verdict stays NOT READY (`STATUS.md`, `final-deliverables.md` section 10); no GO wording added |
| 010 | Final readiness decision with evidence and remaining risks | Implemented | `evidence/s10/readiness-report.md` (NO-GO with risks); `STATUS.md` readiness block |

## Fresh run

```
cd <repo> && section4/.venv/bin/python deploy/pilot/run_smoke.py --otp      # started 2026-11-29T14:55:51Z
P1 scratch database migrated and two engineers seeded
  ✓  1 [chromium] › e2e/multiplayer.e2e.ts:34:5 › P1 shared pilot: create → join → redirect → handoff → approve/apply → stop (35.2s)
  1 passed (38.6s)
exit=0
```

`evidence/p1/live-result.json` (rewritten by this run): `status passed`, `freshDatabase true`, `realPostgres 18`,
`separateBrowserContexts 2`, `consoleOrNetworkErrors 0`, `deletedFileApplied true`, `secondRunFileUntouched true`, legs
"changed proposal re-requires approval", "cross-run isolation", "refresh and reconnect survival"; `worker` "deterministic Docker
stand-in". `evidence/p1/browser.junit.xml` and `multiplayer-complete.png` were rewritten by the same run.

## Invariant test

`section7/e2e/multiplayer.e2e.ts` driven by `deploy/pilot/run_smoke.py` (fails the run on any leg, console or network error);
`deploy/pilot/run_smoke.py --real` asserts the model created the file and the ledger booked a row.

## Residual limits

- No fresh real-engine run this session (key not set); the real leg is dated 2026-10-25 and ran with confinement off
  (container-isolated writes fail on Docker Desktop; native Linux is the supported path).
- One machine; synthetic users and data.

## NEEDS-OWNER / NEEDS-REVIEWER-RUN

Optional: a fresh `--real` on a `:free` model when the key file is set.
