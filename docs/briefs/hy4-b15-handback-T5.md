# hy4 batch 15 hand-back — T5 (takeover boundaries)

## Assumptions

Snapshot `e92fd5a6`; ctl fixture (real 0043, frozen clock, presence tables). Presence rows and settings are seeded through the fixture DB because `ctl`'s app does not mount presence.router. States reached through the real acquire route. No production edit.

Plan: 1. read _grace/_takeable/_connected -> verify: lines printed. 2. 12 pins -> verify: counts twice. 3. five negative controls -> verify: FAIL + cmp. 4. table -> verify: conditions x results.

## Status / duration

DONE. 2026-11-29 09:17–09:21 PKT (~00:04).

## Files written

- `docs/briefs/evidence/mp/test_mp_control_takeover.py`
- `docs/briefs/evidence/mp/control-takeover-2026-11-29.md`

## Counts as printed

`12 passed in 1.60s` first; `12 passed in 1.47s` post-restore; second combined run `19 passed in 2.19s`.

Pinned: 59 s → 409, 60 s → 200 takeover, 61 s → 200 (`control.py:119-134`); live online and idle presence rows at 61 s → 409, expired row → 200; mode `off` → 409 (because `_connected` returns None and `_takeable` requires `is False`), mode `limited` and `full` with no row → 200; audit detail `takeover = holder_disconnected`; viewer 403; non-participant engineer auto-joins and takes over.

## Negative-control evidence

`control.py` backed up; each target `grep -c` = 1 and confirmed FAIL:

1. `_grace` +60: `FAILED` 60 s and 61 s pins.
2. presence query `< :now`: `FAILED` all three presence-row pins.
3. `_connected(...) is True`: `FAILED` grace and presence pins (5 tests).
4. takeover branch `if False`: `FAILED` 59 s pin.
5. audit detail removed: `FAILED ...test_takeover_audit_detail` (`assert ([])`).

`T5 all controls restored: IDENTICAL`.

## Least sure of

The pending/executing-approval takeover cell is not re-exercised here; earlier batch pins cover the approval side but not the combination, and the doc lists it as an open cell.
