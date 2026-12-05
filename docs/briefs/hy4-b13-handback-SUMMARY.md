# hy4 batch 13 hand-back — SUMMARY

Pinned commit (from `git -C "$REPO" log --oneline -1 0c5a064b`):
`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`.
Snapshot `/private/tmp/hy4-b13/snap`; import check gave `/private/tmp/hy4-b13/snap/section4/src/harness_orchestrator/__init__.py`. Runs used the main-checkout venvs, PYTHONPATH at the snapshot, `-p no:cacheprovider` and private `--basetemp` from `mktemp -d /private/tmp/hy4-b13-tmp.XXXX`. No Postgres, Docker, browser, deploys, git writes, secrets, `.env` reads or production edits. Batch span 2026-11-28 23:58:05 – 2026-11-29 00:55 PKT (~00:57).

The one table:

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| R1 — control refusal table | DONE | ~00:17 | Audit reason strings are lowercase (`not_leader`), not HTTP codes; pins assert observed values. |
| R2 — 8 approval cells, leave/lapse | DONE | ~00:10 | Leader-leave guard is redundant with the DELETE predicate; a refactor removing one may not change behavior. |
| R3 — session/workspace scope | DONE | ~00:10 | The workspace 404 is because no workspace row was seeded, not a proven 200 path. |
| R4 — project-socket isolation | DONE | ~00:08 | The two-socket fan-out case is bus-queue level, not two simultaneous MiniWs sessions. |
| R5 — docs vs code | DONE | ~00:07 | Sentences were abbreviated in the table; a full line-by-line audit may need the originals. |
| R6 — executing recovery | DONE | ~00:05 | Engine blocking is inferred from code and an existing test name, not re-run here. |

Files written in the main checkout, all under `docs/briefs/evidence/mp/` unless noted:
- `test_mp_control_refusals.py` (16 passed twice; 5 negative controls) + `control-refusal-table-2026-11-28.md` (12 routes, 32 rows).
- `test_mp_approval_leave_lapse.py` (13 passed twice; 4 negative controls) + `approval-state-table-v3-2026-11-28.md` (88 rows, 0 UNTESTED participant-leave cells; v2 kept).
- `test_mp_session_workspace_scope.py` (8 passed twice; 5 negative controls) + `session-workspace-scope-table-2026-11-28.md`.
- `test_mp_ws_project_isolation.py` (6 passed twice with the section1 venv; 4 negative controls).
- `docs-vs-code-2026-11-28.md` (33 sentences: 27 MATCHES, 2 STALE, 4 UNVERIFIABLE; read-only).
- `test_mp_executing_recovery.py` (13 passed twice; 3 negative controls) + `executing-recovery-table-2026-11-28.md`.
- `hy4-b13-handback-R1.md` … `-R6.md` and this `hy4-b13-handback-SUMMARY.md` in `docs/briefs/`.

Second runs: all four new section4 drafts together printed `50 passed, 870 warnings in 5.89s`; the section1 draft printed `6 passed in 0.77s`. All snapshot mutations were reverted and proved byte-identical with `cmp` (control.py, collab.py, participation.py, discussion.py, notifications.py, eventbus.py, app.py). Every mutation target was checked for uniqueness with `grep -c`/`grep -n` first and each control was confirmed to fail. No production `*/src/*` file in the main checkout changed.

NEEDS-REVIEWER-RUN: two simultaneously open project sockets with a published event (R4, bus-queue level only); alertmanager runtime claims (R5); anything requiring Postgres, Docker or a browser. No verdict was written on the four open multiplayer questions, audit scope, path normalization, pilot-flag coverage or executing-recovery intent.
