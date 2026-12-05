# hy4 batch 9 hand-back — M4 (presence, participation and notification edges)

## Assumptions

Same snapshot `0c5a064b` and run recipe. Pure functions (`bucket`, `merge_status`, `quiet_until`, `resolve`) need no DB; the four capacity/HTTP cases use the part-41 SQLite fixture. Synthetic seat users are injected into `test_presence_support.USERS` with `monkeypatch.setitem`, never into the source tree. No production edit in the main checkout.

Plan: 1. read the pure functions -> verify: boundary conditions noted. 2. draft tests -> verify: pass count. 3. four negative controls -> verify: failing lines + cmp. 4. post-restore re-run -> verify: unchanged count.

## Status / duration

DONE. 2026-11-28 21:35–21:41 PKT (~00:06).

## Files written

- `docs/briefs/evidence/mp/test_mp_presence_notify_edges.py` (draft; copied into snapshot `section4/tests/unit/` to run)

## Test counts as pytest printed

First passing run: `21 passed, 62 warnings in 0.69s`.
Post-restore re-run: `21 passed, 62 warnings in 0.72s`.
Combined second run: `54 passed, 5 xfailed, 483 warnings in 2.79s`.

No xfails and no DEFECT? findings. Two observations kept as assertions of current behavior, not verdicts: (a) a more specific notification scope can turn a channel OFF even when a broader scope turned it ON (`notify.py:81-92`); (b) a quiet window ending in DST spring-forward's skipped hour resolves with the pre-transition UTC offset (`notify.py:121-129`) — the draft only asserts a non-None result at or after `now` for that case.

## Negative-control evidence

Backups made with `cp` to `presence.py.mine` and `notify.py.mine`; all mutations/reverts via the edit tool; restores proved with `cmp`.

1. `presence.py` bucket edge 300 → 301: `FAILED ...test_bucket_boundaries_are_half_open[300]` with `assert 'under_5_min' == 'under_1_hour'`; cmp `M4 NC1 cmp: IDENTICAL`.
2. `presence.py` `merge_status` ignores the live online row: `FAILED ...test_merge_status_many_tabs_online_beats_idle_and_disconnected` with `assert {'status': 'idle'} == {'status': 'online'}`; cmp `M4 NC2 cmp: IDENTICAL`.
3. `notify.py` remove midnight wrap: `FAILED ...test_quiet_until_crosses_midnight` and both unknown/None-zone cases, e.g. `assert None == datetime.datetime(2026, 1, 2, 7, 0, tzinfo=datetime.timezone.utc)`; cmp `M4 NC3 cmp: IDENTICAL`.
4. `notify.py` specific scopes never override: `FAILED ...test_resolve_precedence_run_over_session_over_team` with `assert ('on', 'urgent') == ('off', 'urgent')`; cmp `M4 NC4 cmp: IDENTICAL`.

## Least sure of

The DST spring-forward expectation: a quiet window whose end falls in a nonexistent local hour has no single obvious UTC instant, and the draft deliberately pins only the weak invariant (result exists and is not before `now`).
