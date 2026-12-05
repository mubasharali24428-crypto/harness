# hy4 batch 10 hand-back — N5 (pilot allowlist on every family)

## Assumptions

Snapshot `0c5a064b`; PYTHONPATH included section1/src so the notify app could be built in the section4 pytest process. The notify route uses a local FastAPI app with the real `harness_identity.notifications.router` and migration 0046 on SQLite. An `xfail(strict=True)` cell means the family does not consult the flag on the chosen route — an observation, not a ruling. No production edit in the main checkout.

Plan: 1. read `test_pilot_flag_rollback.py` pattern -> verify: same four flag shapes. 2. draft 5×4 cases -> verify: counts. 3. negative control on `pilot_allowed` -> verify: failing line + cmp. 4. second run -> verify: unchanged count.

## Status / duration

DONE. 2026-11-28 22:01–22:04 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/test_mp_pilot_flag_all_families.py` (draft; copied into snapshot `section4/tests/unit/` to run)

## Counts as printed

First passing run: `23 passed, 3 xfailed, 121 warnings in 2.17s`.
Post-restore re-run: `23 passed, 3 xfailed, 121 warnings in 1.96s`.
Combined second run with N4: `32 passed, 3 xfailed, 319 warnings in 3.68s`.

## Required 5 families × 4 cases table

| Family / representative route | team on allowlist | team off allowlist | flag unset | whitespace / trailing comma |
|-|-|-|-|-|
| collab — GET /runs/{runId}/participants | pass | pass (404 PILOT_NOT_ENABLED, gate honoured) | pass | pass |
| participation — POST /participation/prefs | pass | **xfail** (200, flag ignored) | pass | pass |
| presence — GET /runs/{runId}/presence | pass | **xfail** (200, flag ignored) | pass | pass |
| discussion — GET /runs/{runId}/comments | pass | pass (404 PILOT_NOT_ENABLED, gate honoured) | pass | pass |
| notify — GET /api/v1/notifications | pass | **xfail** (200, flag ignored) | pass | pass |

Result: **collab and discussion honour the flag; participation, presence and notify ignore it** on the selected routes. There are also 3 extra passing cases: the direct `pilot_allowed` rule test and the two "off allowlist" tests for the gated families are counted in the 23 passed.

## Negative-control evidence

`collab.py` backed up to `collab.py.mine` with cp; `pilot_allowed` mutated to `return True`; restores via the edit tool.

- Failing run: `FAILED ...test_collab_off_allowlist_is_refused` with `assert (200 == 404)` and `FAILED ...test_pilot_allowed_rule_for_the_four_flag_shapes` with `assert True is False`; `2 failed, 24 deselected in 0.81s`.
- Restore: `N5 NC cmp: IDENTICAL`.

## Least sure of

Whether the notify family's result would change if the route were called through the section1 app's real auth dependency instead of the overridden principal; the flag is not referenced anywhere in `notifications.py`, so I expect not.
