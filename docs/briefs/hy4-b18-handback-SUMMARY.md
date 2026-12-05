# hy4 batch 18 hand-back — SUMMARY

Pinned commit (read-only git): `9fdf62b5 test: quiet sqlite datetime and starlette-httpx warnings in section1 and section5`. Imports verified inside the snapshot for `harness_orchestrator` (PP4/PY4) and `harness_identity` (PP1/PY1). Snapshots: `/private/tmp/hy4-b18/snap` (all tasks), `snap2` (W1 text-only diff proposal), `snap3` (W5 sleep(0) patch). No Postgres, Docker, browser, installs, deploys, git writes, secrets, .env reads, or production edits. No multiplayer decision was settled.

**Environment of every count:** W1 = snapshot **section4 venv**; W1 diff before/after = snap2 section4 venv; W2 and W4 = snapshot **section1 venv**; W3 = snapshot **section7 vitest** with node_modules symlinked from the main checkout (no install); W5 = snapshot **section1 venv**, full suite with six extra draft test files copied into tests/ (hence 1370 passed/68 skipped, not the reviewer's 1302/68 in a clean checkout); W6 = snapshot **section4 venv**. No full-suite count was re-run inside the main checkout.

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| W1 — wedged staging through the real route | DONE | ~00:17 | `service.py:2205` read; `staging.stage` called directly and raises; `_stage_outputs` itself not run. |
| W2 — routes that remove a leftover | DONE | ~00:14 | Owner transfer on the org-linked team is NEEDS-REVIEWER-RUN; route-only team re-seat substituted. |
| W3 — UI error-code reachability | DONE | ~00:15 | Reachability is a static module→route-family mapping, not a runtime trace. |
| W4 — email delivery job | DONE | ~00:14 | Digest audit row written in source but not asserted; delivery sink is in-memory. |
| W5 — full-suite flake hunt | baseline DONE; patched 6+3 INCOMPLETE (stopped after a 3 h hang) | ~00:18 baseline + partial patch | Two Loop A runs had `1 error` with no saved output; contention loop shares `/tmp/opencode` DB_DIR; patched run 3 reproduced the warning. |
| W6 — takeover during an in-flight apply | DONE | ~00:16 | Two TestClients in one process/file-backed SQLite, not multi-process; fake clock. |

## Files
Hand-backs in `docs/briefs/`: `hy4-b18-handback-W1.md` … `-W5.md`, `-W6.md` and this summary.
Drafts/evidence in `docs/briefs/evidence/mp/`: `test_mp_wedged_staging_route.py`, `test_mp_wedged_staging_patched.py`, `wedged-staging-route-2026-11-29.md`; `test_mp_leftover_removal_routes.py`, `leftover-removal-routes-2026-11-29.md`; `extract_codes_ast.py`, `collab.codes2.test.tsx`, `ui-error-code-reachability-2026-11-29.md`; `test_mp_quiet_hours_delivery_job.py`, `quiet-hours-delivery-job-2026-11-29.md`; `scim-fullsuite-flake-2026-11-29.md`; `test_mp_apply_during_takeover.py`, `apply-during-takeover-2026-11-29.md`.
Also edited: `test_mp_leftover_caps_real_app.py` — deleted the assert-less `test_grep_for_a_route_that_closes_a_leftover` (4 parametrized cases; V3 went 7 → 3 tests, re-run 3 passed).

## Negative controls
W1 5, W2 5, W3 3, W4 4, W6 5 — all uniqueness-checked (each `grep -cF` = 1, except W4 control 4 counted with Python `str.count`), each seen to FAIL, each restored `cmp IDENTICAL`. W5 has no control by design; its unpatched loops are the control.
- W1 control 1 made the route stop raising; W1 control 2 made `pending_groups` stop raising; both are snapshot-copy mutations.
- W2 control 1 changed the exact behaviour pinned (the session DELETE stops freeing the seat).
- W3 control 1 **deleted a code from PLAIN_ERRORS** and failed only that code's `it.each` case; control 3 changed the fallback and failed the 108 non-table codes.
- W4 control 1 is the reviewer's exact "most specific enabled quiet row" mutation: it fails the W4 job test; control 2 is the same mutation in `notify.py` and fails 5 fixed-V2 tests. The reviewer's V2 file (with scope ids passed) was used as the base.
- W6 control 1 makes the post-takeover completion succeed for the old leader (2 failed), showing the test sees it. One W6 control failed only via the wrapper's 15 s pause-point timeout and was reported as such; a first malformed W6 control 5 edit caused a syntax error, was restored, and re-applied correctly.
No test was written without asserts: the previous assert-less grep test was deleted, not carried.

## Claims NOT re-printed with evidence here
1. W1 — `_stage_outputs`'s `"staging failed: ..."` string and any effect of the text-only diff outside snap2; `service.py:2205` was read and `staging.stage` executed directly, but the service method was not run.
2. W2 — owner transfer on the org-linked V3 team (scratch app lacks `policy_documents`, `sqlite3.OperationalError`); route-only team re-seat with a new UI token; `leaderCleared=false` is a fixture property, not a collab-table reading.
3. W3 — reachability of any individual code is a static reading, not a runtime trace; six UI-table-only codes have no AST site in the two source trees; no live 429/UI response was reproduced.
4. W4 — digest audit `notification.digest_sent` is written at `notifications.py:1110` but not asserted; no live SMTP; `email_attempts` read from source/`_set_email`.
5. W5 — the two Loop A runs with `1 error` (output not saved); the reviewer's three clean full-suite runs and the 1302/68 count (not re-run here); only 3 of 6 patched sequential runs completed before the job hung, and no patched contention pairs ran.
6. W6 — multi-process/threaded behaviour beyond one Python process; the fake clock's 61 s advance is not wall time; no live Postgres lease.
7. Batch 17 claims the reviewer already corrected are carried into these hand-backs but were not re-verified here except where a new test covers them (V2's vacuous pin, V3's assert-less test, V5's 68/160 count, V1's low-layer stuck case, V6's unproven patch).

## NEEDS-REVIEWER-RUN
Live Postgres gates, Docker/sandbox confinement, browser/e2e, route-only re-seat with a new UI token, owner transfer on an org-linked team, takeover during an apply in a real multi-process deployment, live 429/UI checks, and the unrun patched W5 loops (P-A-4..6, P-B-1..3).
