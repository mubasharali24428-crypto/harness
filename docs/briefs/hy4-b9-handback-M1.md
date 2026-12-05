# hy4 batch 9 hand-back — M1 (denial-matrix gaps)

## Assumptions

Snapshot pinned from `git -C "$REPO" archive 0c5a064b`; commit line: `0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`. Import check: `harness_orchestrator` resolved to `/private/tmp/hy4-b9/snap/section4/src/harness_orchestrator/__init__.py`. All runs used the main-checkout section4 venv, PYTHONPATH at the snapshot, `-p no:cacheprovider` and a private `--basetemp` from `mktemp -d /private/tmp/hy4-b9-tmp.XXXX`. Routes were enumerated with `app.openapi()["paths"]` after including api/participation/presence/discussion/notifications routers (never `app.routes`): printed `ROUTE_COUNT 45` (37 path patterns). No deploys, docker, git writes, secrets, .env reads or `*/src/*` edit in the main checkout.

Plan: 1. pin snapshot -> verify: `cat-file -t` prints `commit` and import path starts with `$SNAP`. 2. enumerate routes -> verify: printed count 45. 3. classify refusal paths and locate tests -> verify: table row count. 4. draft tests and run -> verify: pass/xfail count. 5. three negative controls -> verify: failing run line + cmp.

## Status / duration

DONE. 2026-11-28 21:18–21:26 PKT (~00:08).

## Files written (main checkout only)

- `docs/briefs/evidence/mp/test_mp_denial_gaps.py` (draft; copied into snapshot `section4/tests/unit/` to run)
- `docs/briefs/evidence/mp/denial-gap-table-2026-11-28.md`

## Test counts as pytest printed

Draft, first run: `11 passed, 3 xfailed, 56 warnings in 1.01s`.
Draft, second run with all three drafts together: `54 passed, 5 xfailed, 483 warnings in 2.79s` (M1 portion unchanged).

Draft-only xfails are strict and report these DEFECT? findings (no fix applied):
- `participation.py:122-123` observe `ROLE_CHANGED` refusal writes no audit row.
- `participation.py:148-149` participate `ROLE_CHANGED` refusal writes no audit row.
- `presence.py:330` heartbeat `NOT_PARTICIPANT` refusal writes no audit row.

Required hand-back sentence: **2 routes have a refusal path with no test at all** (participation `observe` and `participate`, the `ROLE_CHANGED` 409 race); **participation has the most**. A further 11 audit-precision gaps (status tested, audit row not) are covered by the draft.

## Negative-control evidence

Snapshot files backed up with `cp … .mine` before each mutation; each mutation applied and reverted with the edit tool; every restore proved with `cmp`.

1. `api.py` — `return` inserted at the top of `_audit_guard_denial`. Failing run: `FAILED tests/unit/test_mp_denial_gaps.py::test_participation_cross_team_404_has_exactly_one_audit[observe]` with `AssertionError: Expected one authz.denied audit row; got []` and `1 failed, 4 warnings in 0.60s`. Restore: `NC1 cmp: IDENTICAL`.
2. `api.py` — ownership-denial code `NOT_FOUND` → `FORBIDDEN`. Failing run: `FAILED tests/unit/test_mp_denial_gaps.py::test_presence_cross_team_404_has_exactly_one_audit[presence]` with `Failed: Expected NOT_FOUND: {"detail":{"error":{"code":"FORBIDDEN",...}}}`. Restore: `NC2 cmp: IDENTICAL`.
3. `collab.py` — `return` inserted in `audit_denial`. Failing run: `FAILED tests/unit/test_mp_denial_gaps.py::test_participation_cross_team_404_has_exactly_one_audit[mute]` with `AssertionError: Expected one authz.denied audit row; got []`. Restore: `NC3 cmp: IDENTICAL`.

Discarded attempt (reported for completeness): mutating `participation.py` to stop raising `ROLE_CHANGED` left the strict-xfail test xfailed (the missing audit row still failed it), so it was not a usable control; restored, `participation.py restore cmp: IDENTICAL`.

## Least sure of

Whether the 11 "status tested but audit row untested" rows should be called NONE gaps or merely weaker-than-the-matrix coverage; the hand-back sentence uses the stricter no-test-at-all definition.
