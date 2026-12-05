# hy4 batch 13 hand-back — R4 (project-socket isolation at bus level)

## Assumptions

Snapshot `0c5a064b`; draft copied to snapshot `section1/tests/` and run with the section1 venv and PYTHONPATH `contracts/src:section1/src`. Uses the single-loop `MiniWs` driver from test_ws_auth.py. No Postgres, Docker or browser. No production edit.

Plan: 1. read ws fixtures -> verify: MiniWs + db pattern. 2. draft 6 tests -> verify: counts twice. 3. four negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-29 00:35–00:43 PKT (~00:08).

## Files written

- `docs/briefs/evidence/mp/test_mp_ws_project_isolation.py`

## Counts as printed

`6 passed in 0.63s` first; `6 passed in 0.65s` second. Covered: (a) team-A user on team-B project → 4404, same code as unknown project; (b) bus fan-out keyed only by project id (one queue gets the frame, the other stays empty); (c) project moved to another team fails `principal_still_valid` on recheck; (d) team-B run id on a team-A collab socket → 4404; (e) one user with seats in two teams opens both project sockets.

## Negative-control evidence

`eventbus.py` and `app.py` backed up with cp; targets checked with grep -n/-c (fan-out line 1, project ownership check 1, run-owned check 1, project validity check 1); restores via edit tool + cmp.

1. fan-out key hardcoded to `proj-1`: `FAILED ...test_bus_fanout_is_keyed_only_by_project` (`assert b.get_nowait() is frame`); `R4 NC1 cmp: IDENTICAL`.
2. project ownership check dropped: `FAILED ...test_team_a_user_cannot_subscribe...` and `...unknown_project...`; `R4 NC2 cmp: IDENTICAL`.
3. collab run-ownership check disabled: `FAILED ...test_collab_socket_with_foreign_run_closes_4404`; `R4 NC3 cmp: IDENTICAL`.
4. moved project stays valid: `FAILED ...test_project_moved_to_other_team_fails_the_next_recheck` with `assert True is False`; `R4 NC4 cmp: IDENTICAL`.

## Least sure of

The "two sockets open at once; B's event reaches only B" case is covered at bus-queue level, not with two simultaneously open MiniWs sessions; a full socket-level version remains NEEDS-REVIEWER-RUN.
