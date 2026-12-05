# hy4 batch 11 hand-back — SUMMARY

Pinned commit (from `git -C "$REPO" log --oneline -1 0c5a064b`):
`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`.
Snapshot `/private/tmp/hy4-b11/snap`; import check gave `/private/tmp/hy4-b11/snap/section4/src/harness_orchestrator/__init__.py`. All runs used the main-checkout section4 venv with PYTHONPATH at the snapshot, `-p no:cacheprovider` and a private `--basetemp` from `mktemp -d /private/tmp/hy4-b11-tmp.XXXX`. No deploys, docker commands, git writes, secrets, `.env` reads, installs or production edits. Batch span 2026-11-28 22:13:11–22:37:xx PKT (~00:24).

The one table:

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| P1 — flag-bypass impact map | DONE | ~00:09 | Notify read/dismiss/snooze row deltas are 0 in the minimal fixture, so the doc reports observed 200/no-row rather than claiming those handlers never write. |
| P2 — approval state machine | DONE | ~00:05 | Several rejected/expired × leader-change/participant-leave cells marked UNTESTED may have indirect coverage I did not recognize by name. |
| P3 — digest properties | DONE | ~00:03 | 5000 seeded tuples are a regression probe, not an injectivity proof. |
| P4 — erasure/removal matrix | DONE | ~00:03 | NOT FOUND cells may be handled in a route I did not find; recorded as NOT FOUND, not "nothing happens". |
| P5 — flood and rate limits | DONE | ~00:02 | "UNBOUNDED" for `/approvals` is from the registry; runtime behavior in the deployed app is NEEDS-REVIEWER-RUN. |
| P6 — decision-record draft | DONE | ~00:02 | Whether the `#p-d7` register anchor is still correct; copied from the reference draft without rechecking the register. |

Files written in the main checkout:
- `evidence/mp/test_mp_flag_bypass_pins.py` — `40 passed` twice (2.00 s / 2.41 s); 4 negative controls, cmp IDENTICAL.
- `evidence/mp/flag-bypass-impact-2026-11-28.md` — 13 participation/presence + 14 notify routes with status, row deltas and cross-team 404 citations.
- `evidence/mp/test_mp_approval_state_gaps.py` — `8 passed` twice; 4 negative controls, cmp IDENTICAL.
- `evidence/mp/approval-state-table-2026-11-28.md` — 88 cells = 88 table rows; 2 live-PG-only lists plus 3 reviewer cells.
- `evidence/mp/test_mp_digest_properties.py` — `6 passed` twice; 3 negative controls, cmp IDENTICAL.
- `evidence/mp/test_mp_erasure_edges.py` — `5 passed` twice; 3 negative controls, cmp IDENTICAL.
- `evidence/mp/erasure-removal-matrix-2026-11-28.md` — 9 tables × 4 events = 36 cells.
- `evidence/mp/test_mp_rate_limits.py` — `8 passed` twice; 3 negative controls, cmp IDENTICAL. Route × cap × tested table in the P5 hand-back.
- `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md` — unsigned, 3 questions × 3 options, no selection, sign-off blank; all 18 cited evidence files verified with `test -e` (output in P6 hand-back).
- `hy4-b11-handback-P1.md` … `hy4-b11-handback-P6.md` and this `hy4-b11-handback-SUMMARY.md`.

Second run: all five new Python drafts together printed `67 passed, 622 warnings in 4.24s`. All snapshot mutations were reverted and proved byte-identical with `cmp` (participation.py, presence.py, collab.py, discussion.py, retention.py, delivery.py, erasure.py). No production `*/src/*` file in the main checkout was changed.

NEEDS-REVIEWER-RUN: the live-PG approval cells listed in P2, deployed-app per-IP limiter behavior in P5, and anything requiring Postgres/docker/browser. No verdict was written on the three open multiplayer questions; P6 leaves them to a person.
