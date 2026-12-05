# hy4 batch 13 hand-back — R6 (executing approvals and crash recovery)

## Assumptions

Snapshot `0c5a064b`. Executing state reached only through real routes; frozen clock advances 2 hours past the 3600 s TTL. No production edit. Open question only — no recovery path chosen.

Plan: 1. grep executing readers/writers -> verify: file:line list. 2. draft tests -> verify: pass count twice. 3. three negative controls -> verify: failing lines + cmp. 4. table -> verify: actor x action rows.

## Status / duration

DONE. 2026-11-29 00:50–00:55 PKT (~00:05).

## Files written

- `docs/briefs/evidence/mp/test_mp_executing_recovery.py`
- `docs/briefs/evidence/mp/executing-recovery-table-2026-11-28.md`

## Counts as printed

`13 passed, 317 warnings in 1.87s` first; `13 passed, 317 warnings in 2.38s` post-restore; combined second run `50 passed, 870 warnings in 5.89s`.

Findings pinned: after 2 hours the row still lists as executing and still counts as open; claim again is refused (409 for executors, 403 for a third participant); decide is 403/409; amend is 403 NOT_REQUESTER or 409 NOT_AMENDABLE; the requester can still complete ok=true→completed or ok=false→failed; a new leader after handoff can complete. No startup sweep was found that moves an abandoned executing row.

## Negative-control evidence

`collab.py` backed up with cp; targets checked with grep -c (claim CAS 1, complete CAS 1; the amend pattern had 4 matches so the amend-specific surrounding text was used); restores via edit tool + cmp.

1. claim CAS state approved→executing: `FAILED` claim-again pins (`assert 409 == 200` in fixture setup); `R6 NC1 cmp: IDENTICAL`.
2. complete CAS state executing→approved: `FAILED ...test_completer_can_finish_even_after_two_hours[ok]` and `[not_ok]`; `R6 NC2 cmp: IDENTICAL`.
3. amend CAS extended to executing: `FAILED ...test_amend_is_refused_for_every_actor[requester]` with `assert 200 in (403, 409)`; `R6 NC3 cmp: IDENTICAL`.

## Least sure of

The engine-side blocking claim comes from reading `collab.py:1324,1518` and the existing test name, not from a fresh run of that engine test in this batch.
