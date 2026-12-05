# Takeover while an apply is in flight — 2026-11-29 (W6)

Snapshot `9fdf62b5` (section4 imports verified inside it). Draft
`test_mp_apply_during_takeover.py` copied to the snapshot's section4/tests/unit with the
batch-17 drafts it imports. **2 passed twice** (0.79 s, 0.83 s) in the snapshot's **section4
venv**, `PYTHONPATH=$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src`, private
basetemp, `-p no:cacheprovider`. Real routes, real DB, real `staging.apply_group`; the only
doubles are a `Path.write_bytes` wrapper that blocks on a `threading.Event` and a fake clock
(moved 61 s). No production edit; no ruling.

## How the two threads share state
`thread_client()` builds a **new FastAPI app** including the same `orch_router` and
`control_router`, with `dependency_overrides[get_principal] = lambda: principal("lead")`; the DB
is shared through `api._service` (set by the `ctl` fixture) and the staging root through the
`api._staging_root` monkeypatch from `setup_staged`. The worker thread runs the apply request on
its own TestClient; the main thread advances `as_.clock` 61 s and posts
`POST /api/v1/orchestrator/runs/r1/control/acquire` as `eng3`, then sets the release event.
No SQLite lock error appeared in either cell.

## Table: pause point x actor x answer x final state
| Pause point | Apply request | Final bytes (a, b) | Approval after apply | Audit rows in order | Then: old leader / new leader |
|-|-|-|-|-|-|
| first `Path.write_bytes` (claim already ran as **old leader**) | **403 `NOT_LEADER`** | `a-new, b-new` (apply_group landed both) | `executing`, outcome `None` | `approval.requested, approval.approved, approval.claimed, control.acquired` — **no `approval.completed`** | old `complete` 403 `NOT_LEADER`; new `complete` 200 → row `failed` |
| before `claim_approval` (worker paused at the start) | **403 `NOT_LEADER`** | `a-old, b-old` (unchanged) | `approved`, outcome `None` | `approval.requested, approval.approved, control.acquired` | old `complete` 403 `NOT_LEADER`; new `complete` 409 `NOT_EXECUTING` |

The staged approval's requester is `system:staging` (V4), so after the takeover
`_require_executor` (`collab.py:1169-1173`) refuses the old leader even for the `complete_approval`
**inside** the apply path (`api.py:1402-1404`). Only `StagingError` is caught there, so the
`CollabError` surfaces as the apply request's 403. The important consequence — pinned, not
endorsed — is that in the first cell the bytes were fully landed while the approval was left
`executing` and the requester saw a 403: the apply itself had already finished before completion
was refused. A new leader can then complete the row to `failed`.

## Negative controls (all in the snapshot copy, restored byte-identically)
| # | file | old → new (exact) | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | collab.py | `    if p.userId != row.requester_user_id and p.userId != await _leader_id(db, run_id):` → `    if False:  # MUTATION-W6-1` | 1 | `2 failed` | **post-takeover completion must succeed for the old leader when the guard is off** — the control that shows the test sees this behaviour |
| 2 | control.py | `                takeover = True` → `                takeover = False  # MUTATION-W6-2` | 1 | `1 failed, 1 passed` | the lease actually changes hands |
| 3 | control.py | `    return timedelta(seconds=max(0, collab._int_env(DISCONNECT_ENV, 60)))` → `... + 60  # MUTATION-W6-3` | 1 | `2 failed` | 61 s is past the disconnect timeout |
| 4 | staging.py | `                tpath.write_bytes(val)` → `                pass  # MUTATION-W6-4` | 1 | `1 failed, 1 passed` in **15.92 s** — the wrapper's 15 s wait expired because the pause point was removed; reported as a pause-point-not-reached failure, not a bytes assertion | the worker really pauses at the first write |
| 5 | collab.py | `            db, p, run_id, "approval.claimed", approval_id,` → `... "approval.mutated", approval_id,  # MUTATION-W6-5` | 1 | `1 failed, 1 passed` | the audit order includes `approval.claimed` |
First attempt at control 5 replaced only the quoted substring and produced a syntax error; it was
restored and re-applied as the full line above. All five restores printed `IDENTICAL` via
`cmp`; after all restores, 2 passed again.
