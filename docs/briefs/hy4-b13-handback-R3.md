# hy4 batch 13 hand-back — R3 (session and workspace scope)

## Assumptions

Snapshot `0c5a064b`. Fixture builds SQLite with real 0040/0041/0045/0046 migrations and mounts orch + discussion + notifications routers; missing columns/tables added after PRAGMA checks. No production edit.

Plan: 1. build fixture -> verify: 8 scenarios. 2. draft pins -> verify: pass count twice. 3. five negative controls -> verify: failing lines + cmp. 4. table -> verify: scope x scenario rows.

## Status / duration

DONE. 2026-11-29 00:25–00:35 PKT (~00:10).

## Files written

- `docs/briefs/evidence/mp/test_mp_session_workspace_scope.py`
- `docs/briefs/evidence/mp/session-workspace-scope-table-2026-11-28.md`

## Counts as printed

`8 passed, 96 warnings in 1.45s` first; `8 passed, 96 warnings in 1.62s` post-restore; combined second run `50 passed, 870 warnings in 5.89s`.

Observed (table in doc): session cross-team 404, non-member 404, soft-removed member still 200 (session_members is independent of team seat), mention of non-member ignored (1), session scope-pref PUT 200 with a preference row, workspace scope-pref 404 because no workspace row was seeded, run scope-pref 422 VALIDATION_ERROR, session scope not pilot-gated (200 with excluding allowlist). File:line for each row was printed before writing.

## Negative-control evidence

`discussion.py` and `notifications.py` backed up with cp; uniqueness checked (`_session_access` refusal 1, SCOPE_KINDS 1, etc.); restores via edit tool + cmp.

1. `_session_access` final refusal disabled: `FAILED ...test_session_cross_team_is_404_pin` and `...non_member`; `R3 NC1 cmp: IDENTICAL`.
2. `SCOPE_KINDS` drops session: `FAILED ...[session]` scope-pref PUT; `R3 NC2 cmp: IDENTICAL`.
3. pilot gate added to session scope: `FAILED ...test_session_scope_is_not_pilot_gated_pin`; `R3 NC3 cmp: IDENTICAL`.
4. GET scope-pref kind check disabled (unique via function signature): `FAILED ...test_notify_run_scope_preference_is_422_pin`; `R3 NC4 cmp: IDENTICAL`.
5. `_valid_mentions` returns all ids: `FAILED ...test_session_mention_of_non_member_is_ignored_pin`; `R3 NC5 cmp: IDENTICAL`.

## Least sure of

The workspace scope-pref case returned 404 only because no workspace row was seeded; the doc says so rather than claiming a 200 path I did not exercise.
