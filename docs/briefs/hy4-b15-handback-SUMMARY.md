# hy4 batch 15 hand-back — SUMMARY

Pinned commit (from `git -C "$REPO" log --oneline -1 e92fd5a6`):
`e92fd5a6 test(section4): silence the sqlite datetime adapter warning, filter one third-party notice`.
Snapshot `/private/tmp/hy4-b15/snap`; import check gave `/private/tmp/hy4-b15/snap/section4/src/harness_orchestrator/__init__.py`. Runs used the main-checkout venvs, PYTHONPATH at the snapshot, `-p no:cacheprovider` and private `--basetemp` from `mktemp -d /private/tmp/hy4-b15-tmp.XXXX`. No Postgres, Docker, browser, installs, deploys, git writes, secrets, `.env` reads or production edits. Batch span 2026-11-29 08:56:11–09:25:13 PKT (~00:29). Section4 printed **no warnings**, confirming the new pin.

The one table:

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| T1 — real staging apply | DONE | ~00:08 | Partial-write multi-file case is covered only for success and the unwritable-workspace OSError. |
| T2 — docs audit proper | DONE | ~00:04 | Some MATCHES citations were printed in earlier batches, not re-printed here. |
| T3 — real notification rows | DONE | ~00:05 | One self-notification mutation was vacuous; replaced by the urgent-group control. |
| T4 — removal leftovers | DONE | ~00:04 | Re-seating is pinned at SQL level, not with a new token in the UI. |
| T5 — takeover boundaries | DONE | ~00:04 | Pending/executing-approval takeover cell not re-exercised. |
| T6 — warnings audit | DONE | ~00:04 | Exact split of ~15 ungrouped section1 warnings between two groups. |

Files written, all under `docs/briefs/evidence/mp/` unless noted:
- `test_mp_apply_path_real.py` (7 passed twice, zero warnings; 5 negative controls incl. two staging.py mutations) + `apply-path-real-2026-11-29.md`.
- `docs-vs-code-v3-2026-11-29.md` (108 rows: 103 MATCHES, 2 STALE, 3 UNVERIFIABLE = 2.8%).
- `test_mp_notify_rows.py` (section1, 8 passed twice; 5 negative controls) + `notify-rows-2026-11-29.md`.
- `test_mp_removal_leftovers.py` (section1, 5 passed twice; 3 controls + one redundant-guard note) + `removal-leftovers-2026-11-29.md`.
- `test_mp_control_takeover.py` (12 passed twice; 5 negative controls) + `control-takeover-2026-11-29.md`.
- `warnings-proposals-2026-11-29.md` (read-only suite runs; proposed diffs only).
- `hy4-b15-handback-T1.md` … `-T6.md` and this `hy4-b15-handback-SUMMARY.md` in `docs/briefs/`.

Second runs: section4 drafts together `19 passed in 2.19s`; section1 drafts together `13 passed, 40 warnings in 0.82s`. All mutation targets were uniqueness-checked and each accepted control was seen to FAIL; all restores proved byte-identical with `cmp`. No production `*/src/*` file changed.

NEEDS-REVIEWER-RUN: real sandbox confinement, live Postgres, browser work, re-seating with a new token in the UI, and the pending/executing-approval takeover cell. No verdict was written on any of the open multiplayer decisions.
