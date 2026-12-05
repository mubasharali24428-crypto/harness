# hy4 batch 17 hand-back — SUMMARY

Pinned commit (read-only git): `9fdf62b5 test: quiet sqlite datetime and starlette-httpx warnings in section1 and section5`. Import checks resolved inside `/private/tmp/hy4-b17/snap` for both harness_orchestrator and harness_identity. A second snapshot `/private/tmp/hy4-b17/snap2` was used only for the V6 fixture patch. No Postgres, Docker, browser, installs, deploys, git writes, secrets, .env reads or production edits. No multiplayer decision was settled.

**Environment of every count:** V1 and V4 counts are from the snapshot's **section4** venv; V2 and V3 counts from the snapshot's **section1** venv; V5 counts from the snapshot's **section7** vitest with the main checkout's node_modules symlinked; V6 counts from both section1 snapshots (unpatched and patched). No full-suite count was re-run here — batch 16's U4 was not repeated because `git show --stat 9fdf62b5` proves those exact patches are already in HEAD.

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| V1 — partial-apply retry | DONE | ~00:11 | Injected stdlib errors only, not a real disk-full sequence. |
| V2 — scoped quiet hours | DONE | ~00:06 | section1 delivery job read, not executed. |
| V3 — real-app leftover cap | DONE | ~00:07 | Re-seat uses fixture-level setup; route-only re-seat is reviewer-run. |
| V4 — staging with takeover | DONE | ~00:06 | Event half inferred from code; threaded in-flight apply not run. |
| V5 — UI error codes | DONE | ~00:05 | 429 UI text not reproduced with a live response. |
| V6 — teardown flake | DONE | ~00:05 | 0/40 measured; the patch is unproven as a fix. |

Files written under `docs/briefs/evidence/mp/`: `test_mp_partial_apply_retry.py` + `partial-apply-retry-2026-11-29.md`; `test_mp_quiet_hours_scoped.py` + `quiet-hours-scoped-2026-11-29.md`; `test_mp_leftover_caps_real_app.py` + `leftover-caps-real-app-2026-11-29.md`; `test_mp_staging_with_takeover.py` + `staging-with-takeover-2026-11-29.md`; `collab.codes.test.tsx` + `ui-error-code-coverage-2026-11-29.md`; `scim-teardown-flake-2026-11-29.md`. Hand-backs: `hy4-b17-handback-V1.md` … `-V6.md` and this summary in `docs/briefs/`.

Negative controls: V1 6, V2 4, V3 5, V4 5, V5 3 — all uniqueness-checked, each seen to FAIL, all restored `cmp IDENTICAL`; two vacuous attempts (V4 `_takeable`, and V3's first re-seat approach) were reported honestly and replaced. V6 has no control by design; its control loop printed 0/40.

**Claims not re-printed with evidence here:** (1) V3's route-only re-seat with a new UI token — fixture setup substituted, NEEDS-REVIEWER-RUN; (2) V3's "no route closes a leftover" — grep-based over four modules only; (3) V4's collaboration event row — inferred from control.py:81-84 because the fixture has no agent_events table; (4) V4's takeover during an in-flight apply in another thread — NEEDS-REVIEWER-RUN; (5) V5's 429 limiter UI text — classified from mapping source, no live 429; (6) V6's batch 16 warning rate — 0/40 here, the earlier 4 groups were a single observation; (7) the section1 full-suite counts (65 vs 68 skips, 1369 with Postgres) — reported by the reviewer, not re-run here.

NEEDS-REVIEWER-RUN: Postgres gates (65 skips), Docker/sandbox confinement, browser/e2e, route-only re-seat with a new UI token, takeover during an in-flight apply, and live 429/UI checks.
