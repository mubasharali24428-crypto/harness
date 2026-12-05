# hy4 batch 14 hand-back — S6 (apply path and failed apply)

## Assumptions

Snapshot `0c5a064b`. Staging root and `staging.apply_group` injected; real approval routes and SQLite. No sandbox/Docker. States reached through real calls. No production edit.

Plan: 1. read apply route -> verify: file:line. 2. draft 7 tests -> verify: counts twice. 3. four negative controls -> verify: uniqueness + FAIL. 4. table -> verify: state x action rows.

## Status / duration

DONE. 2026-11-29 08:34–08:46 PKT (~00:12).

## Files written

- `docs/briefs/evidence/mp/test_mp_apply_path.py`
- `docs/briefs/evidence/mp/apply-path-2026-11-29.md`

## Counts as printed

`7 passed, 159 warnings in 1.14s` first; `7 passed, 159 warnings in 1.32s` second; combined second run `26 passed, 536 warnings in 3.29s`.

Pinned: apply success lands the file and completes; changed digest refuses at claim before any apply call; StagingError → 409 STAGING_MISMATCH with state failed and the error text in `outcome`; apply twice → 409 NOT_APPROVED; non-executor → 403 NOT_LEADER; no staging root → 409 NO_STAGING; a StagingError before the write leaves workspace bytes identical (hash/bytes check).

## Negative-control evidence

`api.py` and `collab.py` backed up with cp; targets uniqueness-checked (`grep -c`: 2 for `if cfg is None` so apply-specific context used; 1 for the other three) and confirmed FAIL:

1. staging-root check disabled: `FAILED ...test_apply_without_staging_root_is_409` (`TypeError: cannot unpack non-iterable NoneType`); `S6 NC1 cmp: IDENTICAL`.
2. StagingError completes ok=True: `FAILED ...test_apply_staging_error_completes_failed` (`- failed + completed`); `S6 NC2 cmp: IDENTICAL`.
3. error code changed: same test failed (`- STAGING_MISMATCH + APPLY_FAILED`); `S6 NC3 cmp: IDENTICAL`.
4. claim CAS widened to completed: `FAILED ...test_apply_twice_second_is_refused` (`assert (200 == 409)`); `S6 NC4 cmp: IDENTICAL`.

## Least sure of

The "partial write" question is only answered for a StagingError raised before the write; a real `apply_group` that fails mid-write is NOT covered and is listed as an open question/NEEDS-REVIEWER-RUN.
