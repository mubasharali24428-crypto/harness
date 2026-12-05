# hy4 batch 13 hand-back — R1 (control refusal table)

## Assumptions

Snapshot `0c5a064b` (`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`); import path under `/private/tmp/hy4-b13/snap`. Routes from `app.openapi()["paths"]` (api + control routers), not `app.routes`. All mutations were checked unique with `grep -c` first and confirmed to fail before restore (batch 12 lesson a). No production edit.

Plan: 1. enumerate routes -> verify: count 12. 2. build table -> verify: 32 rows. 3. draft pins -> verify: pass count twice. 4. five negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-28 23:58–2026-11-29 00:15 PKT (~00:17).

## Files written

- `docs/briefs/evidence/mp/test_mp_control_refusals.py`
- `docs/briefs/evidence/mp/control-refusal-table-2026-11-28.md`

## Counts as printed

`16 passed, 83 warnings in 1.53s` first; `16 passed, 83 warnings in 1.58s` post-restore; `50 passed, 870 warnings in 5.89s` in the combined second run. Route count = **12**; table rows = **32**. One NONE cell (non-participant on POST /control/request) is listed, not guessed.

## Negative-control evidence

`control.py` and `collab.py` backed up with cp; mutations/reverts via the edit tool; cmp after each.

1. `_mutating` pilot gate removed: `9 failed, 3 passed` among pilot-off pins; `R1 NC1 cmp: IDENTICAL`.
2. `control_view` gate removed: `FAILED ...[view]`; `R1 NC2-4 restore cmp: IDENTICAL`.
3. `intent_get` gate removed: `FAILED ...[intent_get]`.
4. `intent_conflicts` gate removed: `FAILED ...[conflicts]`.
5. `collab.deny_not_leader` audit disabled: `FAILED ...test_non_holder_renew_and_release_leave_one_denial_audit_row_pin`; `R1 NC5 cmp: IDENTICAL`.

Uniqueness: `_api._pilot_gate(actor)` occurs 4 times in control.py, so each mutation used the surrounding function signature; the audit line occurs once. No mutation was accepted on a passing result.

## Least sure of

The audit `reason` strings are lowercase (`not_leader`, `lease_held`), not the HTTP codes; the pins assert the observed lowercase values, which may be a naming detail a person wants to normalize.
