# hy4 batch 10 hand-back — SUMMARY

Pinned commit (from `git -C "$REPO" log --oneline -1 0c5a064b`):
`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`.
Snapshot `/private/tmp/hy4-b10/snap`; import check gave `/private/tmp/hy4-b10/snap/section4/src/harness_orchestrator/__init__.py`. All Python runs used the main-checkout section4 venv, PYTHONPATH at the snapshot, `-p no:cacheprovider`, private `--basetemp` from `mktemp -d /private/tmp/hy4-b10-tmp.XXXX`. Vitest ran from the snapshot with a snapshot-local symlink to the main checkout's existing `section7/node_modules` (no install, no git write). No deploys, docker, git writes, secrets or `.env` reads; no file under `*/src/*` in the main checkout was changed. Batch span 2026-11-28 21:49:25–22:06:20 PKT (~00:17).

The one table:

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| N1 — triage the five xfails | DONE | ~00:02 | Whether the two `ROLE_CHANGED` rows are UNKNOWN or accidental; no document excludes them, but no explicit decision was found. |
| N2 — four uncovered UI states | DONE | ~00:06 | The socket-down test pins poll delays and Retry-After plumbing, not the React hook's interval switch (node env, no jsdom). |
| N3 — live-PG reviewer runbook | DONE | ~00:01 | Whether port 5599 is free on the reviewer's host; it is only an example DSN shape. |
| N4 — discussion and mentions edges | DONE | ~00:03 | Deleting a `team_members` row as a proxy for "removed member" (fixture has no `removed_at` column). |
| N5 — pilot allowlist all families | DONE | ~00:03 | Whether the notify result would change under section1's real auth dependency; the flag is not referenced in `notifications.py`. |
| N6 — realtime/event-bus review | DONE | ~00:02 | Cross-team isolation of the project socket is inferred from project ownership; only run-level isolation has a named test. |

Files written in the main checkout, all under `docs/briefs/`:
- `evidence/mp/xfail-triage-2026-11-28.md` — 5 rows, each with file:line or opened commit hash.
- `evidence/mp/collab.gaps.test.tsx` — 4 tests, `4 passed` twice; 4 negative controls, cmp IDENTICAL.
- `evidence/mp/live-pg-reviewer-runbook-2026-11-28.md` — copy-paste commands, 7 cell names, never-point-at list.
- `evidence/mp/test_mp_discussion_edges.py` — `9 passed` twice; 4 negative controls, cmp IDENTICAL.
- `evidence/mp/test_mp_pilot_flag_all_families.py` — `23 passed, 3 xfailed` twice; 1 negative control, cmp IDENTICAL. 5×4 cell table in the N5 hand-back.
- `evidence/mp/realtime-review-2026-11-28.md` — 18 file:line claims, 17 paths opened, 6 open questions.
- `hy4-b10-handback-N1.md` … `hy4-b10-handback-N6.md` and this `hy4-b10-handback-SUMMARY.md`.

Second runs: the two new Python drafts together printed `32 passed, 3 xfailed, 319 warnings in 3.68s`; `collab.gaps.test.tsx` printed `4 passed` on both runs. All snapshot mutations were reverted and proved byte-identical with `cmp` (collab.py, discussion.py, sharedRunPanel.tsx, collabModel.ts, realtimeCore.ts, collabApi.ts). A mistaken mutation in the batch 9 snapshot was reverted immediately and that file verified against the main checkout.

Corrections carried from the reviewer: the symlink-segment xfail is reclassified as deliberate/non-defect in N1; the three missing-audit-row findings are followed up in N1 and left as real findings with no fix. No new xfail was introduced by N4 or N5 beyond the three N5 observation cells.

NEEDS-REVIEWER-RUN: all live-PG commands in N3; `test_collab_push_pg.py:81` (PG); `multiplayer.e2e.ts` (browser) was not run this batch.
