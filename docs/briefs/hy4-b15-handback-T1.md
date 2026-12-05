# hy4 batch 15 hand-back — T1 (real staging apply)

## Assumptions

Snapshot `e92fd5a6` (`test(section4): silence the sqlite datetime adapter warning, filter one third-party notice`). Only `api._staging_root` is redirected to a temp directory; `staging.py` is never patched (batch 15 lesson i). States reached through real routes. Every mutation uniqueness-checked and confirmed FAIL. No production edit.

Plan: 1. read staging.py + fixtures -> verify: real stage/baseline/apply flow. 2. draft 7 pins -> verify: counts twice, zero warnings. 3. five negative controls (two in staging.py) -> verify: FAIL + cmp. 4. table -> verify: state x action rows.

## Status / duration

DONE. 2026-11-29 08:56–09:04 PKT (~00:08).

## Files written

- `docs/briefs/evidence/mp/test_mp_apply_path_real.py`
- `docs/briefs/evidence/mp/apply-path-real-2026-11-29.md`

## Counts as printed

`7 passed in 1.21s` first; `7 passed in 1.12s` post-restore; second combined run `19 passed in 2.19s`. Section4 prints **no warnings** on this pin, confirming the new commit.

Pinned on real `staging.stage()/pending_groups()/apply_group()`: modify and delete lands with bytes/manifest changes and state completed; staged bytes replaced after approval → 409 STAGING_MISMATCH, state failed, baseline untouched; workspace target changed after staging → withheld bytes win; apply twice → NOT_APPROVED; **an OSError (unwritable workspace) is not caught by api.py:1396-1402 and escapes the TestClient portal while the row stays executing** — refuting the batch 14 stub-based "bytes identical after failed apply" as a statement about a real target; a 2-file group writes both files and clears both manifest entries.

## Negative-control evidence

`staging.py`, `api.py`, `collab.py` backed up with cp; `grep -c` = 1 for each target (except `if cfg is None` = 2, so apply-specific context was used), each confirmed FAIL:

1. `staging.py` digest check `or False`: `FAILED ...test_staged_bytes_changed_after_approval_are_refused` (`assert (200 == 409)`).
2. `staging.py` `manifest.pop` removed: `FAILED ...test_multi_file_group_real_apply_writes_every_file` (`'a' not in {...}`).
3. `api.py` StagingError completes ok=True: same staged-bytes test failed (`- failed + completed`).
4. `collab.py` claim CAS widened to completed: `FAILED ...test_apply_twice_second_is_refused` (`- NOT_APPROVED + STAGING_MISMATCH`).
5. `staging.py` action loop without `modify`: `FAILED ...test_real_modify_lands_and_completes` (`StageReport(... groups=[])`).

All restores: `T1 staging.py/api.py/collab.py restore: IDENTICAL`.

## Least sure of

The partial-write multi-file case is answered only for the success path and the unwritable-workspace OSError; a real mid-write failure with a different first file is not reproduced.
