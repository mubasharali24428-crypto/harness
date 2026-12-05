# Aftermath of a takeover during an apply — 2026-11-29 (X2)

Snapshot `9fdf62b5`; section4 venv; draft `test_mp_takeover_aftermath.py` **2 passed twice** (1.03 s, 0.92 s). Starts from the W6 first pause via the same threaded harness; every following action is a real route. No production edit, no ruling.

## Printed aftermath, first pause (claim ran as old leader)
| Step | Answer |
|-|-|
| GET /runs/r1/approvals | 200; **one row, `executing`, outcome `None`, paths [a,b]** — no hint that bytes landed |
| GET /runs/r1/participants | 200; leader **eng3** |
| GET /runs/r1/collab-history | 200 |
| POST /runs/r1/staged/approvals | 200 with **zero approvals**; manifest on disk is **`{}`** and staged dir is **empty** — `apply_group` finished and cleaned up before completion was refused (X1's stale-manifest wedge does NOT apply here) |
| audit rows in order | `participant.joined, leader.assigned, participant.joined, participant.joined, approval.requested, participant.joined, approval.approved, approval.claimed, control.acquired, authz.denied` — no row says the files landed |
| repo `verify_chain` (`audit_chain.py:192`) | **RAISED** `sqlite3.OperationalError: no such column: chain_pos` — the `ctl` fixture applies 0043 but not 0036; verification needs the Postgres-backed fixture (**NEEDS-REVIEWER-RUN**) |
| complete afterwards | old leader 403 `NOT_LEADER`; new leader 200 (writes `failed`); eng2 403 `NOT_LEADER` |

Because no new approval is filed, the prompt's step 3 (approve and apply a second time on already-matching bytes) is **not reachable** in this state; it is marked NEEDS-REVIEWER-RUN rather than faked with a sequential call. The one available `authz.denied` row is the old leader's refused `complete_approval` from inside the apply path.

## Second pause (worker blocked before claim)
Approvals: one `approved` row, outcome `None`; participants leader eng3; history 200; manifest still has a and b with both staged copies present; POST staged/approvals 200 and reuses the existing approval (no new row); audit adds `control.acquired` and `authz.denied` but no `approval.claimed`; complete: lead 403, eng3 409 `NOT_EXECUTING`, eng2 403. `verify_chain` raises the same missing-`chain_pos` error.

## Negative controls (snapshot copy, restored byte-identically)
| # | file | old → new | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | collab.py | `    if p.userId != row.requester_user_id and p.userId != await _leader_id(db, run_id):` → `    if False:  # MUTATION-X2-1` | 1 | `2 failed` | old leader's post-takeover completion is refused |
| 2 | staging.py | `    (staged / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))
    return paths` → `    pass  # MUTATION-X2-2
    return paths` | 1 | `1 failed, 1 passed` | the manifest is clean after a landed apply (no second approval filed) |
| 3 | control.py | `    return timedelta(seconds=max(0, collab._int_env(DISCONNECT_ENV, 60)))` → `... + 60  # MUTATION-X2-3b` | 1 | `2 failed` | 61 s is past the disconnect timeout |
| 4 | collab.py | `            db, p, run_id, "approval.claimed", approval_id,` → `... "approval.mutated", approval_id,  # MUTATION-X2-4b` | 1 | `1 failed, 1 passed` | `approval.claimed` is in the audit chain |
| 5 | api.py | approval-list return → `raise HTTPException(status_code=500, detail="MUTATION-X2-5")` | 1 | `2 failed` | GET approvals stays 200 |
A first attempt at control 3 (`takeover = True` → `False`) left both tests green (vacuous — the test does not assert the takeover flag) and was replaced by 3b; a first partial-string edit for control 4 caused a syntax error and was replaced by the full-line edit 4b. No audit-chain row was corrupted in the SQLite fixture; the chain-verification control is NEEDS-REVIEWER-RUN. All restores printed `IDENTICAL` via `cmp`.
