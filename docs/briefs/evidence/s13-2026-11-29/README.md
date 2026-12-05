# Session 13 (2026-11-29): matrix re-audit and the 90% attempt

Goal given: move the capability matrix from 50/61 verified (82.0%) to 55/61 (90.2%). **Reached: 55/61 = 90.2%.**
This is the matrix metric, not readiness. Nothing here changes the readiness verdict (NOT READY), authorises a rollout
or touches multiplayer BUILD (P-D7 DEFERRED). Nothing was committed, pushed or deployed.

## 1. Counts (counted from the matrix rows)

| State | Before (re-audit 2026-11-29) | After (2026-11-29) | Rows after |
|---|---|---|---|
| verified | 50 | **55** | 54 plain + 37 (cap 8) |
| implemented | 1 | 0 | none |
| partial | 8 | 4 | 56 + 52, 53, 58 (cap 8) |
| missing | 0 | 0 | none |
| blocked | 2 | 2 | 03, 61 |
| **total** | 61 | **61** | 55+0+4+0+2 = 61; 55/61 = 90.2% (before 50/61 = 82.0%) |

Externally capped or blocked rows were not touched: 03, 37, 52, 53, 58, 61 keep their states.

## 2. Rows flipped to `verified` (strict bar: every directive implemented or out of scope)

| Row | Was | Named limit closed | Directive map and evidence |
|---|---|---|---|
| 26 | implemented | Stale "no key": `--real` passed 2026-10-25; fresh `run_smoke.py --otp` on fresh PostgreSQL 18 | [part26.md](part26.md) |
| 31 | partial | Bucket lifecycle bypassed holds: S3 Object Lock legal holds, drilled live on MinIO; data map covers every table; participant notice | [part31.md](part31.md) |
| 51 | partial | Residency enforced against the declared deployment region; org integrations console; filtered audit view with export; org-admin vs session-leader boundary | [part51.md](part51.md) |
| 55 | partial | Dashboards looked at in Grafana 11.3.0 (two defects fixed); support runbook | [part55.md](part55.md) |
| 57 | partial | In-flight engine spend held in the ledger; org usage view; estimate on the plan gate | [part57.md](part57.md) |

Row 56 was not attempted: it needs a screen-reader pass (owner allowed a VoiceOver toggle) and more pages walked; it stays
`partial`. The owner's localization ruling (out of scope) is recorded here and was not written into
`docs/runbooks/client-support.md`, since row 56 did not move.

## 3. Owner decisions recorded in chat on 2026-11-29

- Verified bar: strict (every directive).
- Row 26: fresh `--otp` run plus the 2026-10-25 `--real` run. No key was set or used in this session.
- Row 31: close the lifecycle gap with S3 Object Lock legal holds.
- Row 51: one declared region per deployment accepted as the residency scope.
- Row 55: use the local `grafana/grafana:11.3.0` image (no pull). Container removed after.
- Row 57: org usage route and billing panel approved.
- Row 56: localization out of scope (ruling); VoiceOver toggle allowed. Not used: row 56 not attempted.

## 4. Full suites (fresh, 2026-11-29, after all changes)

```
cd section1 && .venv/bin/python -m pytest tests -q -p no:cacheprovider   # 1316 passed, 67 skipped in 143.29s
cd section4 && .venv/bin/python -m pytest tests -q -p no:cacheprovider   # 2475 passed, 62 skipped, 1 failed in 176.29s
cd section7 && npx vitest run                                            # 132 files, 1344 tests passed
cd section7 && npx tsc --noEmit -p .                                     # exit 0
python3 scripts/spec_drift.py                                            # "orchestrator specs and UI calls match the router."
```

- The one section4 failure is `test_program_docs.py::test_markdown_links_in_briefs_resolve`, only on three **untracked**
  files written by another session on 2026-11-29 (`evidence/mp/docs-vs-code-v2-2026-11-29.md`,
  `...-or-lost-2026-11-29.md`, `ui-error-code-coverage-2026-11-29.md`). This session did not write or change them and
  left them alone. Every other doc-law test passes (21 of 22), including the counts checks for the matrix and
  `final-deliverables.md`.
- Live PostgreSQL 18 (local `harness-db-1`, throwaway databases):
  - section1 `test_session3_pg.py`: 3 passed (org usage and the integrations console).
  - section4 `test_budget_delivery_live_pg.py` + `test_workspace_jobs_live_pg.py`: 15 passed.
- Spec: `scripts/sdk-gen/specs/identity.openapi.json` gains `GET /orgs/{org_id}/usage`, `GET /orgs/{org_id}/integrations`
  and the optional `/audit` filter parameters. All additive; no frozen contract changed. Both SDKs were regenerated.

## 5. NEEDS-OWNER / NEEDS-REVIEWER-RUN (not simulated)

- Row 31: create the production backup bucket with Object Lock, set `WALG_OBJECT_LOCK=1`, schedule `backup.sh holds`,
  rebuild the walg image (it now installs curl).
- Row 26: a fresh real-engine run needs the owner's OpenRouter key (`run_smoke.py --real`).
- Row 55: Grafana is not deployed by the repo; an operator imports the two dashboards.
- Unchanged: 03 pilot cohort and baseline, 37 live identity provider, 52 independent pen test, 53 cloud restore, 58
  counsel review, 61.

## 6. Secrets

No `.env` file was read. No key was used. Every changed and new file was grepped for key-shaped strings (`sk-…`,
`AKIA…`, `sk_live_`, `ghp_…`, private-key headers): none. The MinIO drill used generated throwaway credentials, passed to
curl on stdin and deleted with the container.
