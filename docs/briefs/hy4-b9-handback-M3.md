# hy4 batch 9 hand-back — M3 (leader-lease state transitions and gaps)

## Assumptions

Same snapshot `0c5a064b` and run recipe. Lease tests use `test_control.py`'s `ctl` fixture (real migration 0043 on SQLite plus a frozen clock at 2030-01-01T12:00Z). Live-PG files skip here (`HARNESS_TEST_PG` unset) and are listed as NEEDS-REVIEWER-RUN, not run. No production edit in the main checkout.

Plan: 1. read the eight lease functions -> verify: file:line notes. 2. build (state,event) table -> verify: 38 rows. 3. draft UNTESTED cells -> verify: pass count. 4. three negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-28 21:31–21:35 PKT (~00:04).

## Files written

- `docs/briefs/evidence/mp/test_mp_lease_gaps.py` (draft; copied into snapshot `section4/tests/unit/` to run)
- `docs/briefs/evidence/mp/lease-transition-table-2026-11-28.md`

## Test counts as pytest printed

Draft first run: `7 passed, 49 warnings in 0.97s`.
Post-restore re-run: `7 passed, 49 warnings in 0.85s`.
Combined second run: `54 passed, 5 xfailed, 483 warnings in 2.79s`.

Required hand-back sentence: **7 cells are live-PG-only**, all skipped here and needing a reviewer run on Postgres: `test_handoff_decided_when_another_decision_commits_first`, `test_leader_changed_when_the_proposer_is_demoted_during_accept`, `test_many_leaders_racing_yield_exactly_one`, `test_concurrent_approve_and_reject_have_one_winner`, `test_pending_approval_and_guidance_cursor_survive_restart`, `test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency`, `test_retention_purge_runs_on_real_postgres`. Three UNTESTED cells remain: sweep on a leaderless run (#3), admin takeover while a handoff is pending (#28), leader's team removed (#38, section1 path, NEEDS-REVIEWER-RUN).

## Negative-control evidence

Snapshot `collab.py` backed up to `collab.py.mine` with `cp`; mutations/reverts via the edit tool; restores proved with `cmp`.

1. Inverted expiry CAS (`expires_at > :now` in `expire_lease_if_due`): `FAILED tests/unit/test_mp_lease_gaps.py::test_expire_lease_if_due_demotes_drops_handoff_and_audits_once` with `KeyError: 'handoffId'` (the read path demoted the live leader before the handoff call); cmp `M3 NC1 cmp: IDENTICAL`.
2. `lease_ttl` floor 30 → 60: `FAILED ...test_lease_ttl_env_zero_or_negative_floors_at_30s[zero]` and `[negative]` with `assert 60.0 == 30`; cmp `M3 NC2 cmp: IDENTICAL`.
3. Sweep counts every run and selects all leases: `FAILED ...test_sweep_expired_leases_releases_only_due_runs` with `assert 2 == 1`; cmp `M3 NC3 cmp: IDENTICAL`.

Discarded attempts (both reverted, cmp identical): selecting all leases without changing the count left the sweep test passing because the inner expiry CAS still returned None for the live run; counting every selected run without changing the selection likewise passed. The two mutations together produced the control above.

## Least sure of

Whether cell #38 (leader's team removed) belongs in this table at all: no collab handler touches leases on team changes, so the expected next state is inferred from the ownership guard rather than from code I could point at.
