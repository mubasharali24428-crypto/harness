# hy4 batch 10 hand-back — N4 (discussion and mentions edges)

## Assumptions

Snapshot `0c5a064b`; runs used the section4 venv, PYTHONPATH at the snapshot, `-p no:cacheprovider` and a private `--basetemp`. Fixture: `test_discussion_support.env` (real migrations 0041/0043/0045, fake notify module). "CURRENT BEHAVIOR" in test names means the behavior is asserted, not endorsed. No production edit in the main checkout.

Plan: 1. read mention/tombstone/moderation/purge/search code -> verify: file:line notes. 2. draft tests -> verify: pass count. 3. four negative controls -> verify: failing lines + cmp. 4. second run -> verify: unchanged count.

## Status / duration

DONE (no xfails: nothing surprising after correcting three of my own test expectations). 2026-11-28 21:58–22:01 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/test_mp_discussion_edges.py` (draft; copied into snapshot `section4/tests/unit/` to run)

## Counts as printed

First passing run: `9 passed, 199 warnings in 1.67s`.
Post-restore re-run: `9 passed, 199 warnings in 1.62s`.
Second combined run with the N5 draft: `32 passed, 3 xfailed, 319 warnings in 3.68s` (N4 portion unchanged).

Checked behaviors: cross-team, no-scope-access and membership-deleted mentions are counted as `ignoredMentions` and produce no `notify.emit` call; the author's own response echoes their own body (the notification side channel does not); tombstoned comments refuse edit/react/promote; engineers cannot moderate and a moderator may moderate their own comment; repeated hide is `changed:false` and deleted is terminal with `COMMENT_DELETED`; purge cutoff is strict and honors `batch=1`; `_like` escapes `%`, `_` and `!`; a 10k query is 422.

## Negative-control evidence

`discussion.py` backed up to `discussion.py.mine` with cp; all mutations/reverts via the edit tool; restores proved with cmp.

1. `_valid_mentions` returns all ids: `FAILED ...test_mention_of_viewer_without_scope_access_is_dropped_and_counted` and `...test_mention_of_removed_member_is_dropped_after_membership_row_is_deleted`; cmp `N4 NC1 cmp: IDENTICAL`.
2. `moderate` deleted-terminal check disabled: `FAILED ...test_double_moderation_is_idempotent_for_hide_but_deleted_is_terminal` with `assert 200 == 409`; cmp `N4 NC2 cmp: IDENTICAL`.
3. `purge_expired` ignores `batch`: `FAILED ...test_purge_cutoff_is_strict_and_batch_smaller_than_row_count` with `assert 3 == 1`; cmp `N4 NC3 cmp: IDENTICAL`.
4. `_like` stops escaping `_`: `FAILED ...test_search_escapes_like_metacharacters_and_keeps_quotes_literal` (extra id in the result set); cmp `N4 NC4 cmp: IDENTICAL`.

Process note: one mutation was first applied to the batch 9 snapshot by mistake; it was immediately reverted and that file was verified byte-identical to the main checkout before any batch 10 mutation was made.

## Least sure of

Whether deleting a `team_members` row is the right proxy for "removed member" — the fixture has no `removed_at` column, so the test simulates removal by row deletion and pins only the observed mention behavior.
