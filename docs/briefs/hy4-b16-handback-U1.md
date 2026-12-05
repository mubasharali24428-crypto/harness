# hy4 batch 16 hand-back — U1 (failure injection in the real apply_group)

## Assumptions
Snapshot e92fd5a6; import path confirmed inside /private/tmp/hy4-b16/snap. Real staging.py and real approval routes; only Path.unlink, Path.mkdir, Path.write_bytes, shutil.copymode, shutil.copy2 are wrapped, one injector at a time, armed after approval. No production edit, no ruling on atomicity.
Plan: 1. read staging.py:259-325 -> verify: real call order; 2. run prior draft -> verify: 31 passed twice; 3. probe all 22 injection points -> verify: full-state table; 4. six uniqueness-checked controls -> verify: FAIL + cmp; 5. doc -> verify: rows equal pins.

## Status / duration
DONE. 2026-11-29 ~09:52–10:02 PKT (~00:10).

## Files
- `docs/briefs/evidence/mp/test_mp_apply_failure_injection.py` (43 passed twice).
- `docs/briefs/evidence/mp/apply-failure-injection-2026-11-29.md` (22-row table).

## Counts as printed
First extended run `19 passed`, after full-state pins `43 passed in 4.34s`, second run `43 passed`. Section4 prints zero warnings on this pin.

22 injection rows (16 modify + 6 delete). Targets are unlinked BEFORE they are written: mkdir#1/#3 and write_bytes#1/#2 leave the target missing. The manifest is persisted only at staging.py:320, so every aborted apply leaves stale entries and pending_groups() raises FileNotFoundError once a staged file was consumed. The row stays executing because api.py:1394-1402 catches only StagingError. Regeneration reuses the executing row, files a new pending row beside it, or cannot compute groups. Delete groups have only four unlink steps (unlink#5/#6 never fire and the apply completes 200). The action-mismatch guard at staging.py:266 has its own message; the later check at :280-281 makes it redundant in effect (confirmed by mutation: only the message changes).

## Negative-control evidence
staging.py/api.py/collab.py cp-backed. uniqueness: guard266=1, tpath.unlink=1, manifest.pop=1, tpath.write_bytes=1, api `except staging.StagingError`=1, collab live-query context=1.
1. guard removed -> `FAILED ...action_mismatch` (Actual message: staged content no longer matches the approved proposal).
2. tpath.unlink -> pass -> 11 full-state rows FAIL.
3. manifest.pop -> pass -> `FAILED ...delete-5` and `delete-6`.
4. write_bytes -> pass -> `FAILED ...clean_run` (FileNotFoundError on ws/a).
5. api except widened to OSError -> 16 injected rows FAIL.
6. collab live query without executing -> 4 reuse rows FAIL.
One vacuous control (widening the invalidating UPDATE to executing) left all tests green because the reuse branch returns first; reported honestly and replaced by control 6. All restores: `cmp IDENTICAL`.

## Least sure of
The partial-write window is pinned for injected stdlib errors, not for a real disk-full/interrupt sequence; no ruling on atomicity.
