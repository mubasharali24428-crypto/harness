# hy4 batch 20 — SUMMARY

Pinned commit (read-only git): 9fdf62b5 test: quiet sqlite datetime and starlette-httpx warnings in section1 and section5. No new commits. All work in snapshots under /private/tmp/hy4-b20/; MAIN-checkout writes are only under docs/briefs/. No multiplayer BUILD, no git writes, no Docker, no Postgres, no browser, no secrets/.env, no process signalled except my own timed-out subprocesses, no ruling on any open decision.

Environment of every count: Y1 = snapshot 9fdf62b5 with the section1 venv; imports confirmed at /private/tmp/hy4-b20/snap/... . Y2 extractor = snapshot section1 venv; vitest = snapshot section7 with node_modules symlinked from the checkout (no install). Y3 = its own snapshot tree (see its hand-back). Y4 = snapshot /private/tmp/hy4-b20/y4-snap, section1 venv. No count was re-run in the main checkout. Every full-suite run used a private HY4_DB_DIR and a private --basetemp.

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| Y1 — leak root cause, diff, guard, hang | DONE (hang N=30/6, no fix claim) | ~50 min | Leak count 41 vs reviewer's 42; hang rates taken under load; 560-prefix N=6. |
| Y2 — UI codes v4 and gap lists | DONE | ~20 min | v4's 112 N/A and 26 UNRESOLVED are static; no live UI/429 response. |
| Y3 — eleven-question decision pack | DONE | ~40 min | 209 flips are a sum over focused runs, not one suite; live cells carried. |
| Y4 — route-only OTP re-seat | DONE | ~10 min | Setup uses DB-seeded helper admin and migration-0041 DDL; re-invite semantics unruled. |

## Files
Hand-backs docs/briefs/hy4-b20-handback-Y1.md, -Y2.md, -Y3.md, -Y4.md plus this summary. Evidence/drafts in docs/briefs/evidence/mp/: flake-root-cause-2026-11-29.md, dispose-engines-5-files.diff.txt, test_every_async_engine_is_disposed.py, runtime-leak-guard-conftest-DRAFT.txt; ui-error-code-gap-v4-2026-11-29.md, extract_codes_ast_v4.py, six *.gap4.test.tsx; multiplayer-decision-pack-2026-11-29.md; otp-reseat-and-two-team-2026-11-29.md, test_mp_otp_reseat.py. Outputs: /private/tmp/hy4-b20/runs/.

## Negative controls
Y1: guard control (remove one dispose -> guard fails naming that file), probe sensitivity control (remove one dispose -> probe writes 2 leaks), cmp IDENTICAL both. Y3: two controls (rows 7 and 11) with grep -cF = 1, named FAILED lines, cmp IDENTICAL, and 1 passed on re-run. Y2: four controls (dict-literal shape; list-A key; dead key; fallthrough text), grep -cF = 1 each, each FAIL, cmp IDENTICAL; one vacuous first attempt reported and replaced. Y4: three controls (409 code consumption, removal revocation, single-team login), grep -cF = 1, each FAIL, cmp IDENTICAL; three vacuous first attempts reported and replaced. Y3: see its hand-back.

## Claims NOT re-printed with evidence here
1. Y1 — the one-test leak difference (41 vs 42), the reviewer's 3/3 failing drafts configuration (did not reproduce in my 2 runs), the 4/30 vs 3/30 hang rates, and the 1/6 vs 0/6 prefix rates are in the hand-back/evidence doc with full output paths, not repeated here.
2. Y2 — the 63 dict-literal sites, 26 UNRESOLVED helpers, lists A/B/C, and all four control diffs/lines live in the evidence doc; I did not re-print 959 lines.
3. Y4 — full 409 body, all eight two-team attempts, and both rows' ids/states live in the evidence doc.
4. Y3 — the 32 per-option diffs, run ledger and control text live in the 737-line decision pack, not repeated here.
5. The reviewer's batch 19 verdict and the 1302/68 baseline are carried as context, not re-verified.

## Every test with no assert
None written in batch 20. The guard is an assert-based test; the OTP, vitest and extractor checks all assert.

## Classifications made from fewer than all sites
- Y1: the "five leaky files" conclusion is from 79 section1 test files with create_async_engine; the probe's 41 leaked tests are one run only.
- Y2: v4's 26 UNRESOLVED route classifications are by AST call graph from the named helpers, not by runtime tracing; list C (177 codes) is from the printed UI fallthrough paths, not a live browser.
- Y4: "no new token obtainable" is from eight attempted routes on the scratch app, not every possible app configuration.
- Y3: the 11 row classifications use the specific pinned tests named in each row and a focused subset of drafts per option, not the full draft set in one run.

## NEEDS-REVIEWER-RUN
Postgres with migrations applied, full CI suite, live SMTP/browser/429, configured-IdP SSO, real OTP re-seat under a deployed multi-process app, a clean idle-machine hang sample (>10 prefix runs), and any ruling on the eleven open multiplayer questions.
