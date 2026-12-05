# hy4 batch 9 hand-back — SUMMARY

Pinned commit (saved from `git -C "$REPO" log --oneline -1 0c5a064b`):
`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`.
Snapshot: `mkdir -p /private/tmp/hy4-b9/snap && git -C "$REPO" archive 0c5a064b | tar -x -C /private/tmp/hy4-b9/snap`. Import check passed: `harness_orchestrator.__file__` = `/private/tmp/hy4-b9/snap/section4/src/harness_orchestrator/__init__.py`. All pytest runs used the main-checkout section4 venv, PYTHONPATH pointed at the snapshot, `-p no:cacheprovider` and a private `--basetemp` from `mktemp -d /private/tmp/hy4-b9-tmp.XXXX`. No deploys, no docker commands, no git writes, no secrets, no .env reads, no production change. Batch span 2026-11-28 21:17:24 to 21:44:xx PKT (~00:27); durations are approximate wall time from file mtimes and the `date` command.

The one table:

| Task | Status | Duration | Least sure of |
|-|-|-|-|
| M1 — denial-matrix gaps | DONE | ~00:08 | Whether the 11 status-tested-but-audit-untested rows count as gaps or merely weaker-than-the-matrix coverage; the hand-back uses the strict no-test-at-all definition. |
| M2 — approval digest / replay adversarial | DONE (2 DEFECT? xfails, not fixed) | ~00:05 | Whether the two `validate_paths` xfails are a defect or an accepted limitation of a non-symlink-resolving prefix check. |
| M3 — leader lease transitions | DONE | ~00:04 | Cell #38 (leader's team removed): no collab handler touches the lease, so the expected state is inferred from the ownership guard. |
| M4 — presence/participation/notify edges | DONE | ~00:06 | The DST spring-forward quiet window whose end is a nonexistent local hour; the draft pins only a weak invariant. |
| M5 — UI/backend contract review | DONE | ~00:02 | Whether `instructionId` in the redirect response is a live contract field or stale; openapi does not declare it. |
| M6 — B-09 threat-model input | DONE | ~00:03 | Whether the claim count should include all 51 Table A rows or only the 16 numbered facts; both are printed. |

Files written in the main checkout, all under `docs/briefs/` (all untracked test drafts, none in `section*/tests/`):
- `evidence/mp/test_mp_denial_gaps.py` — 11 passed, 3 xfailed, 56 warnings (first run); 3 negative controls, cmp IDENTICAL each.
- `evidence/mp/denial-gap-table-2026-11-28.md` — 45-route enumeration (`ROUTE_COUNT 45`).
- `evidence/mp/test_mp_approval_adversarial.py` — 15 passed, 2 xfailed, 319 warnings (first run) and again after restores; 5 negative controls, cmp IDENTICAL each.
- `evidence/mp/lease-transition-table-2026-11-28.md` — 38 cells, 7 live-PG-only.
- `evidence/mp/test_mp_lease_gaps.py` — 7 passed, 49 warnings; 3 negative controls, cmp IDENTICAL each.
- `evidence/mp/test_mp_presence_notify_edges.py` — 21 passed, 62 warnings; 4 negative controls, cmp IDENTICAL each.
- `evidence/mp/ui-contract-review-2026-11-28.md` — 12 calls, 7 states (4 uncovered); vitest 37 passed (twice).
- `evidence/mp/threat-model-inputs-2026-11-28.md` — 67 file:line claims, 14 paths opened, 7 open questions.
- `hy4-b9-handback-M1.md` … `hy4-b9-handback-M6.md` and this `hy4-b9-handback-SUMMARY.md`.

Second runs: all four drafts together printed `54 passed, 5 xfailed, 483 warnings in 2.79s`; `collab.test.tsx` printed `37 passed (37)` on both runs (856 ms, 830 ms).

DEFECT? findings reported, none fixed:
- `collab.py:115-130` — `validate_paths` accepts symlink-style segments and duplicate/case-variant path lists (strict xfail in M2).
- `participation.py:122-123` and `:148-149` — `ROLE_CHANGED` refusals write no audit row (strict xfails in M1).
- `presence.py:330` — heartbeat `NOT_PARTICIPANT` refusal writes no audit row (strict xfail in M1).

NEEDS-REVIEWER-RUN: the 7 live-PG cells in M3 (all `*_live_pg.py` tests skip without `HARNESS_TEST_PG`), `multiplayer.e2e.ts` in M5 (browser + live app), and M3 cell #38 (leader's team removed, a section1 path).
