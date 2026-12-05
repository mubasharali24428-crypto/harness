# Wedged staging state through the real routes — 2026-11-29 (W1)

Snapshot `9fdf62b5`, verified imports inside `/private/tmp/hy4-b18/snap` (and `snap2`).
Draft `test_mp_wedged_staging_route.py` copied to the snapshot's section4/tests/unit with the
three batch-17 drafts it imports. **11 passed twice** (1.68 s, 1.53 s) in the snapshot's
**section4 venv** with `PYTHONPATH=$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src`,
private basetemp, `-p no:cacheprovider`. No src in the main checkout was edited. No ruling.

## How the state is reached
V1 harness `setup_staged` + `decide` + one `Injector(monkeypatch,"copymode",2)` on the real
`staging.apply_group`. The injected OSError escapes `api.py:1396-1402` (only `StagingError` is
caught), so `complete_approval` is never called: the approval stays `executing`.
On disk `.staged/r1/manifest.json` still lists **a and b** — `manifest.pop(p, None)` changed the
in-memory dict but `staging.py:320` (the only write) was never reached. Staged copy `files/a` was
already deleted, so `staging.pending_groups` (`staging.py:177,197,213`) raises FileNotFoundError.
Observed state tuple `(sorted(manifest), staged_a_exists, staged_b_exists) ==
(["a","b"], False, True)`.

## Route matrix (real app, real routes, printed)
| Call | Result |
|-|-|
| `POST /api/v1/orchestrator/runs/r1/staged/approvals` | **raises FileNotFoundError** (api.py:1371, no guard) |
| `GET /runs/r1/approvals` | 200; one approval, state `executing`, paths `["a","b"]` |
| `GET /runs/r1/participants` | 200; lead/eng2/view |
| `POST /runs/r1/approvals/{a}/apply` | 409 `NOT_APPROVED` (row is executing) |
| `POST /runs/r2/staged/approvals` (same workspace) | 200 `{"approvals":[]}` (no `.staged/r2`) |
| `POST /runs/r1/approvals/{a}/complete` ok=false | 200, state `failed`; the staged route **still raises** after |

`service.py:2205` (`_stage_outputs`) calls `staging.stage`, **not** `staging.pending_groups`.
But `stage()` internally calls `_groups`, which reads the staged files; a direct call in the wedged
state raises the same FileNotFoundError (verified). Its caller's `except Exception` (service.py:2216)
turns that into the string `staging failed: ...`. I did not run `_stage_outputs` itself (it needs a
service engine); that part is read from code, not executed.

## What clears it (each in a fresh wedged state)
| Action | State after | Staged route works again? |
|-|-|-|
| `staging.stage("r1",...)` again (service.py:2205 shape) | unchanged | no — `stage()` itself raises FileNotFoundError |
| delete `manifest.json` by hand | manifest empty | **yes** — 200 `{"approvals":[]}` |
| restart-shape client (fresh TestClient, same app/DB/root) | unchanged | no — still raises |
| `complete ok=false` on the failed row again | row `failed`, manifest unchanged | no — still raises |

## Same wedge at the other interrupt points
All six probed points leave `(["a","b"], False, True)` and make both `pending_groups` and the
`POST staged/approvals` route raise: `unlink#4, unlink#5, unlink#6, mkdir#3, write_bytes#2,
copy2#2`. One line each — every one of them occurs after file a's staged copy was removed and
before the end-of-function manifest write, so the same stale entry is on disk.

## Text-only diff proposal (applied ONLY in `/private/tmp/hy4-b18/snap2`)
```diff
--- a/section4/src/harness_orchestrator/staging.py
+++ b/section4/src/harness_orchestrator/staging.py
@@ -186,6 +186,9 @@
     groups: list[Group] = []
     for action in ("delete", "modify"):
         paths = sorted(p for p, m in manifest.items() if m["action"] == action)
+        if action == "modify":
+            paths = [p for p in paths if (staged / "files" / p).is_symlink()
+                     or (staged / "files" / p).exists()]
         if not paths:
             continue
```
A first attempt inserted a `continue` inside the loop; it stopped the FileNotFoundError but left
`paths` (and therefore `Group.paths`) as `["a","b"]`, so it did not change the filed approval.
It was replaced by the path filter above before any count was accepted.

**Before the diff (snap2):** full staging+collab files (`test_isolation_and_staging.py`,
`test_staging_digest_binding.py`, `test_staging_e2e.py`, `test_collab_backend.py`,
`test_collab_contract.py`, `test_collab_denial_audit.py`, `test_collab_rules_s2.py`,
`test_collab_viewed_detail.py`) = **206 passed in 19.35 s**; `test_mp_wedged_staging_route.py` =
**11 passed** (the unpatched behaviour is pinned there).
**After the diff (snap2):** `pending_groups` returns `[("modify",["b"])]`; `POST staged/approvals`
answers 200 with one **new pending** approval whose DB `paths` is `["b"]`
(`test_mp_wedged_staging_patched.py`, **1 passed twice**); the old pinned W1 file gives
**10 failed, 1 passed** (only `del-manifest` still passes); the full staging+collab set remains
**206 passed in 19.18 s**.

**What the diff changes for a legitimately half-staged run:** a manifest entry whose staged copy is
absent is no longer offered as an approval — the route files approvals only for the staged files
that still exist. For a `modify` interrupted before its target was landed, that change is silently
dropped from the approval flow rather than blocking every route for the run. `delete` groups are
unaffected because they never read a staged copy. No recommendation is made about applying it.

## Negative controls (all in the snapshot copy, restored byte-identically)
| # | file | old → new (exact) | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | api.py | `    groups = await asyncio.to_thread(staging.pending_groups, runId, cfg[0])` → `    try:\n        groups = ...\n    except FileNotFoundError:\n        groups = []  # MUTATION-W1-1` | 1 | `10 failed, 1 passed` | the route raises FileNotFoundError |
| 2 | staging.py | `new = snap[p] if snap and p in snap else _read_staged(staged / "files" / p)` → `... else ("file", b"")  # MUTATION-W1-2` | 1 | `11 failed` | `pending_groups` raises because staged a is missing |
| 3 | api.py | `    return {"approvals": await _collab(lambda f: collab.list_approvals(f, runId))}` → `    raise HTTPException(status_code=500, detail="MUTATION-W1-3")` | 1 | `1 failed, 10 passed` (`test_wedge_route_matrix`) | GET approvals stays 200 while wedged |
| 4 | api.py | `    return await _collab(lambda f: collab.roster(f, runId))` → `    raise HTTPException(status_code=500, detail="MUTATION-W1-4")` | 1 | `1 failed, 10 passed` (`test_wedge_route_matrix`) | GET participants stays 200 while wedged |
| 5 | staging.py | `return json.loads(f.read_text()) if f.exists() else {}` → `return {}  # MUTATION-W1-5` | 1 | `11 failed` | the on-disk manifest is the carrier of the stale entry |
Controls 1 and 2 change the behaviour the task pins (the raised exception), not a neighbouring
line. All five restores printed `IDENTICAL` via `cmp`.
