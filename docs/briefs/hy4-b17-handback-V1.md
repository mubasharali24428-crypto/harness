# hy4 batch 17 hand-back — V1 (retry after a partial apply)

## Assumptions
Snapshot 9fdf62b5 (import verified inside it); real staging.py, collab and api routes; only stdlib disk calls raise, one injector at a time. No production edit; no ruling on atomicity or human-assisted retry.
Plan: 1. read complete_approval/ensure_staged_approvals -> verify: real recovery path; 2. six injection points x full sequence -> verify: 7 passed twice; 3. six controls -> verify: FAIL + cmp; 4. table.

## Status / duration
DONE. 2026-11-29 ~10:26–10:37 PKT (~00:11).

## Files
- `docs/briefs/evidence/mp/test_mp_partial_apply_retry.py` (7 passed twice).
- `docs/briefs/evidence/mp/partial-apply-retry-2026-11-29.md` (54-row step table).

## Counts as printed
First `7 passed in 2.44s`; second `7 passed in 1.90s`. The five clean points end with a-new+b-new, empty staged and manifest and a new approval row (failed old + completed new). `copymode#2` has no regeneration: the stale on-disk manifest makes `pending_groups()` raise FileNotFoundError, so the retry never runs; final bytes are a-new+b-new but baseline b and manifest stay stale (a mix). A fresh TestClient on the same DB/staging dir sees the executing row and can complete ok=false and retry it.

## Negative-control evidence
staging.py/collab.py/api.py cp-backed; each exact target `grep -c` = 1 (the manifest write line alone appears twice, so the `return paths` context was used). Old → new text:
1. `        manifest.pop(p, None)` → `        pass  # MUTATION-V1-1` → `5 failed, 2 passed`.
2. `                tpath.write_bytes(val)` → `                pass  # MUTATION-V1-2` → `7 failed`.
3. `    (staged / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))` → `    pass  # MUTATION-V1-3` → `5 failed, 2 passed`.
4. `    new = "completed" if ok else "failed"` → `    new = "completed"  # MUTATION-V1-4` → `7 failed`.
5. `                " WHERE id = :i AND state = 'executing'"` → `... 'pending'...` → `7 failed`.
6. `        except staging.StagingError as e:` → `        except (staging.StagingError, OSError) as e:` → `7 failed`.
All restores: `cmp IDENTICAL`.

## Least sure of
The partial-write window is pinned for injected stdlib errors, not a real disk-full/interrupt sequence.
