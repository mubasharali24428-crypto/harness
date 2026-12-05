# hy4 batch 11 hand-back — P3 (digest properties)

## Assumptions

Snapshot `0c5a064b`. `hypothesis` is NOT installed in the section4 venv (import failed), so `random.Random(20261128)` is used; nothing was installed. No production edit.

Plan: 1. read `proposal_digest` -> verify: field layout noted. 2. draft tests -> verify: pass count. 3. three negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-28 22:27–22:30 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/test_mp_digest_properties.py`

## Counts as printed

First passing run `6 passed in 0.32s`; post-restore `6 passed in 0.32s`; second combined run `67 passed, 622 warnings in 4.24s`.

## Findings (pinned, not rulings)

- 5000 seeded distinct canonical tuples produced 5000 distinct digests. An earlier iteration of the test erroneously counted path-order permutations as distinct inputs and hit a "collision"; the test now sorts paths before canonicalization, matching `sorted(paths)` in `collab.py:98`. No code defect indicated.
- Path order is ignored; duplicates and case variants remain distinct digest inputs (`collab.py:98`), pinned.
- Empty content equals omitted content (`if content:` at `collab.py:99-100`), pinned.
- NFC and NFD unicode forms hash differently (no normalization), pinned.
- A one-character change to any of the four fields changes the digest, pinned.

## Negative-control evidence

`collab.py` backed up with cp; mutations/reverts via edit tool; cmp after each restore.

1. Drop content from hash input: `FAILED test_5000_seeded_tuples_do_not_collide` (`digest collision for ('delete', …)`) and `FAILED test_each_field_changes_the_digest_by_one_character` (`assert 4 == 5`); cmp `P3 NC1 cmp: IDENTICAL`.
2. Remove path sorting: `FAILED test_path_order_is_ignored_but_duplicates_are_not` (digest mismatch); cmp `P3 NC2 cmp: IDENTICAL`.
3. Replace JSON field separators with separator-less concatenation: `FAILED test_field_boundary_shuffles_do_not_collide` (`assert 7 == 8`, the two boundary-shuffle cases collapse); cmp `P3 NC3 cmp: IDENTICAL`.

## Least sure of

Whether 5000 seeded tuples is enough to support an injectivity *claim*; it is a regression probe, not a proof, and the hand-back says so.
