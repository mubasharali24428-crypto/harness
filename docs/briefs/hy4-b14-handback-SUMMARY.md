# hy4 batch 14 hand-back — SUMMARY

Pinned commit (from `git -C "$REPO" log --oneline -1 0c5a064b`):
`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`.
Snapshot `/private/tmp/hy4-b14/snap`; import check gave `/private/tmp/hy4-b14/snap/section4/src/harness_orchestrator/__init__.py`. Runs used the main-checkout venvs, PYTHONPATH at the snapshot, `-p no:cacheprovider`, private `--basetemp` from `mktemp -d /private/tmp/hy4-b14-tmp.XXXX`. No Postgres, Docker, browser, installs, deploys, git writes, secrets, `.env` reads or production edits. Batch span 2026-11-29 08:11:29–08:46:07 PKT (~00:35).

The one table:

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| S1 — close batch 13 gaps | DONE | ~00:08 | Control-request pin needs a live holder; non-participant aspect not isolated from no-holder case. |
| S2 — real team removal | DONE | ~00:05 | Scope-pref 200 after re-seating is NEEDS-REVIEWER-RUN (roster fixture lacks the routers). |
| S3 — other UI families | DONE | ~00:03 | New tests exercise mappers/models, not full panel rendering. |
| S4 — notification recipients | DONE | ~00:04 | "Kinds that notify nobody" is from grep of call sites, not a runtime sweep. |
| S5 — docs vs code v2 | DONE | ~00:03 | 107 of 130 rows are UNVERIFIABLE; mechanical enumeration outran code printing. |
| S6 — apply path | DONE | ~00:12 | Partial-write failure mid-`apply_group` is not covered. |

Files written in the main checkout, all under `docs/briefs/evidence/mp/` unless noted:
- `test_mp_batch13_gaps.py` (12 passed twice; 5 negative controls) + `approval-state-table-v4-2026-11-29.md` (88 rows, 0 UNTESTED, stale headers removed) + `executing-recovery-table-v2-2026-11-29.md` (engine-gate row corrected).
- `test_mp_removal_memberships.py` (section1, 4 passed twice; 4 negative controls) + `removal-membership-matrix-2026-11-29.md` (11 tables × 2 events, file:line).
- `collab.gaps2.test.tsx` (vitest 4 passed twice; 4 negative controls) + `ui-contract-review-v2-2026-11-29.md` (25 calls, 8 states).
- `test_mp_notify_recipients.py` (7 passed twice; 4 negative controls) + `notify-recipients-2026-11-29.md` (8 events × 7 rule columns).
- `docs-vs-code-v2-2026-11-29.md` (130 rows: 20 MATCHES, 3 STALE, 107 UNVERIFIABLE; read-only) — control.md:32 reclassified MATCHES with control.py:121.
- `test_mp_apply_path.py` (7 passed twice; 4 negative controls) + `apply-path-2026-11-29.md` (state × action table, open questions).
- `hy4-b14-handback-S1.md` … `-S6.md` and this `hy4-b14-handback-SUMMARY.md` in `docs/briefs/`.

Second runs: section4 drafts together `26 passed, 536 warnings in 3.29s`; section1 draft `4 passed in 0.36s`; vitest `4 passed` twice. All 25 mutation targets were uniqueness-checked and every control was seen to FAIL; all restores proved byte-identical with `cmp`. No production `*/src/*` file changed.

NEEDS-REVIEWER-RUN: scope-preferences after re-seating (S2), real sandbox staging with confinement (S6), live-PG and browser work. No verdict was written on audit scope, path normalization, pilot-flag coverage or fail-open values, lease release at removal, rate-limit coverage, or executing-recovery intent.
