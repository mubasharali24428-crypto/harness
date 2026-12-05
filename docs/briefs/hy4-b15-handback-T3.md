# hy4 batch 15 hand-back — T3 (real notification rows)

## Assumptions

Snapshot `e92fd5a6`; section1 venv with section4/src on PYTHONPATH. Real section4 `notify.emit` on the real section1 0046 SQLite fixture (`make_env`); only the DB/clock are doubled. No production edit.

Plan: 1. build fixture with collateral tables -> verify: emits succeed. 2. draft 8 pins -> verify: counts twice. 3. five negative controls -> verify: FAIL + cmp. 4. event x channel table -> verify: rows.

## Status / duration

DONE. 2026-11-29 09:08–09:13 PKT (~00:05).

## Files written

- `docs/briefs/evidence/mp/test_mp_notify_rows.py`
- `docs/briefs/evidence/mp/notify-rows-2026-11-29.md`

## Counts as printed

`8 passed in 0.48s` first; `8 passed in 0.50s` second; second combined section1 run `13 passed, 40 warnings in 0.82s`.

Pinned: same `approval:`/`handoff:` dedupe key twice → one row with count=1; two mentions → one row; urgent and normal with the same source are separate rows because the urgent marker is in `group_key` (`notify.py:293-294`); kind mute suppresses; soft-removed seat and stranger both `rejected/not_in_team` (`notify.py:265-269`); self is never notified by `collab._notify`. Table records the events that notify nobody (approval decided/expired, control, lease expired) and their collab-event/audit channels.

## Negative-control evidence

`notify.py` backed up; `grep -c` = 1 for member check, mute check, res.rowcount; = 2 for `if dedupe_key` so both were changed; all confirmed FAIL:

1. team-member check removed: `FAILED ...test_non_member_and_soft_removed_are_rejected` (`- rejected + created`).
2. `res.rowcount != 1` disabled: `FAILED` both dedupe pins (`count: 2`).
3. mute return removed: `FAILED ...test_muted_run_suppresses_emission` (`- suppressed + created`).
4. both `if dedupe_key` disabled: `FAILED` both dedupe pins (`count: 2`).
5. urgent group marker removed: `FAILED ...test_urgent_and_normal_are_separate_groups` (`assert (1 == 2)`).

All restores cmp IDENTICAL (one malformed attempt was reverted from backup and is reported in the hand-back trail).

## Least sure of

A self-notification mutation on collab.py did not fail the self pin because `_emit` rejected for an unrelated reason in that fixture; it is reported as a vacuous control and replaced by control 5.
