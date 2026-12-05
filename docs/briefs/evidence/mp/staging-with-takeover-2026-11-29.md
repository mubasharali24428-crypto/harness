# Staging combined with a lease takeover — 2026-11-29 (V4)

Snapshot `9fdf62b5`. Draft `test_mp_staging_with_takeover.py`: **5 passed** twice. The `ctl` fixture
(`test_control.py:72-113`) already mounts both `orch_router` (request/decide/claim/complete/apply) and
`control.router` on one app, DB and presence tables; `setup_staged` (`test_mp_apply_path_real.py:30-65`)
only redirects `api._staging_root`. All cells use real HTTP requests; cell 4's OSError is injected
into a stdlib disk call by the V1 harness. No ruling.

Printed deciding code: `control.py:374-412` (acquire/takeover, `control.acquired`), `:81-84`
(`_record` = `collab._event` + `collab._audit`), `:120-134` (grace and `_takeable`);
`collab.py:1170-1173` (`_require_executor`: requester or current leader); `staging.py:296-320`
(apply loop); `api.py:1392-1405` (claim → apply → complete, catches only StagingError).

## Table: cell x actor x answer x state

| Cell | Actor | Answer | Approval state / files | Evidence |
|-|-|-|-|-|
| staged group, +61 s takeover, new leader decides | eng3 | 200 | `approved`; files untouched | control.py:374-412; collab.py:1112-1133 |
| then new leader applies | eng3 | 200 | `completed`; a-new + b-new land | staging.py:296-320; api.py:1392-1405 |
| audit order for that cell | — | `control.acquired` then `approval.completed` (printed `AUDIT-CELL1 ['control.acquired','approval.completed']`); detail `takeover=holder_disconnected` | — | control.py:81-84,406-408 |
| after takeover, old leader decides | lead | 403 `NOT_LEADER` | stays `pending`; files untouched | collab.py:1112,1125-1133 |
| after takeover, old leader applies | lead | 403 `NOT_LEADER` | same | collab.py:1170-1173 |
| approved by old leader, applied after takeover | lead → eng3 | old apply 403, new apply 200 | `approved` → `completed`; b-new lands | collab.py:1170-1173 |
| apply route claims then hits injected `unlink#2` OSError | lead | OSError escapes (no HTTP answer) | `executing` | api.py:1394-1402; staging.py:299 |
| takeover of that executing row | eng3 | 200 `takeover=true` | row stays `executing` | control.py:374-412 |
| complete ok=false | lead | 403 `NOT_LEADER` | `executing` | collab.py:1170-1173 |
| complete ok=false | eng2 (proposal author, NOT the staged requester) | 403 `NOT_LEADER` | `executing` | collab.py:1172 (`system:staging` is the requester) |
| complete ok=false | eng3 (new leader) | 200 | `failed` | collab.py:1207-1229 |
| regeneration after that failure | `ensure_staged_approvals` | new pending row id ≠ old | new leader can retry | collab.py:1497-1566 |
| takeover while a pending staged approval exists | eng3 | audit adds only `control.acquired`; no `approval.*` row; approval state unchanged | `pending` | control.py:81-84,396-408 |

Cell 5 (takeover while an apply is in flight in another thread) is **NEEDS-REVIEWER-RUN**: no
threaded harness was built here.

## Controls

Each file cp-backed; each target `grep -c` = 1; each accepted control seen to FAIL; all restores
`cmp IDENTICAL`:

1. `control.py:121` grace +60 → all 5 tests failed.
2. `control.py:407` takeover detail → `"mutated"` → `assert 'mutated' == 'holder_disconnected'`.
3. `control.py:396` `takeover = True` → `False` → 5 tests failed (the response flag and audit detail).
4. `collab.py:1172` executor check → `if False:` → old leader/eng2 complete became 200.
5. `staging.py:306` `tpath.write_bytes(val)` → `pass` → 2 apply tests failed.

One vacuous control: disabling `_takeable` (`control.py:391`) left all 5 tests green because the
takeover is already legal at +61 s; reported honestly and replaced by control 3.
