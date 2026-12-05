# Audit-log integrity for multiplayer events — 2026-11-28 (batch 12 Q5)

Snapshot `0c5a064b`. Drafts: `test_mp_audit_static.py` (9 tests, no database, `9 passed` twice) and `test_mp_audit_chain_pg.py`
(8 tests, live Postgres, `8 passed` twice on a throwaway PostgreSQL 18.4 on port 5599, loopback only, data under `/private/tmp/c12`, never the
compose database). Neither edits the verifier. **Pins current behaviour. No ruling.**

## Answers with file:line

1. **Who writes multiplayer audit rows.** Raw `INSERT INTO audit_log` in `collab.py:154` (`_audit`), `discussion.py:213`, `presence.py:118`
   (participation and notify route through `presence.audit` / section1 `emit_audit`, `notifications.py:309-314`); 19 raw INSERT sites in total, all in
   `section4/src/harness_orchestrator` (pinned by `test_the_inventory_of_writer_sites_is_pinned`). No application code updates or deletes
   `audit_log` (`test_no_source_updates_or_deletes_audit_log`), and no INSERT names `chain_pos`, `prev_hash`, `row_hash` or `seq`.
2. **Are `authz.denied` rows in the chain?** Yes. `collab.audit_denial` (`collab.py:434-458`) calls the same `_audit` (`:154`) in its own session,
   so the AFTER INSERT trigger `audit_log_seal` seals it like any row (test `..._including_denials_are_chained_and_verify_clean`).
3. **What seals the chain.** `section1/migrations/0036_audit_hash_chain.sql`: trigger `audit_log_seal` (deferred, after insert) sets `chain_pos`,
   `prev_hash`, `row_hash` from the singleton `audit_chain_head`; trigger `audit_log_no_update` raises `audit_log is append-only` on any
   UPDATE except the sealing one (test `..._database_itself_refuses_an_edit_with_triggers_on`).
4. **Who verifies and when.** `verify_chain` (whole ledger) is run by `section1/scripts/verify_audit_chain.py`; `verify_window` by
   `POST /audit/verify` (admin only, `app.py:903-935`, answers 503 on a database without the trigger function) and by the audit pack
   (`audit_pack.py:170`); a scheduled job appends the chain head to an external anchor (`deploy/runners/services.py:518-521`,
   `audit_anchor.py:56`). No scheduled `verify_chain` run was found in the repository.
5. **SQLite.** The verifier needs `audit_row_hash`, a PL/pgSQL-era SQL function and triggers (`audit_chain.py` header: "Postgres only"),
   so the SQLite fixtures cannot verify anything; what they can show is the static writer inventory (item 1). The tamper tests therefore ran on Postgres.
6. **Denial evidence is capped.** `DENIAL_AUDIT_CAP = 120` refusals per principal per minute, then one `DENIAL_AUDIT_CAP` marker row, then nothing
   (`collab.py:419-432`, `434-458`); a failure to write the row is swallowed and logged (`except Exception`, `:455-458`). Test
   `..._past_the_per_minute_cap_are_dropped_not_chained`: 135 refusals leave 121 rows (120 + 1 marker).
7. **Actor on a row.** `_audit` looks the actor up in `team_members` by user id (`collab.py:146-150`); for a system actor (`control.expired`) or a
   removed person the member id is NULL and the user id lives only in `detail`.

## Tamper table (all on rows written by real collab calls)

| Tamper | Detected by `verify_chain`? | Message (`audit_chain.py`) | Test |
|-|-|-|-|
| none | no problems; `rows_checked` equals the row count | — | `test_collab_rows_including_denials_...` |
| edit `detail.digest` of the `approval.approved` row | yes | "row content was modified" naming that row's seq | `test_editing_an_approval_row_detail_...` |
| delete the `authz.denied` row (middle) | yes | "gap in chain ... (rows removed)" | `test_deleting_a_middle_row_...` |
| delete the newest row | yes | "chain head is at position N but the last row is N-1" | `test_deleting_the_newest_row_...` |
| insert a forged `approval.approved` row with the seal trigger off | yes | row with no `chain_pos` (loose row) | `test_a_forged_row_written_around_the_seal_trigger_...` |
| swap the `action` of two rows | yes | content modified | `test_swapping_two_rows_actions_...` |
| UPDATE or DELETE with triggers ON | refused by the database | `audit_log is append-only` | `test_the_database_itself_refuses_...` |

Limits (from `audit_chain.py` header, not re-tested): rebuilding the whole chain after an edit passes `verify_chain` and is only caught by the
external anchor (`test_audit_chain_pg.py:327`); retention pruning of the oldest rows is reported as `pruned_prefix`, not as a failure.

## Questions for a person (questions only)
1. Should refusals past the 120/min cap raise something louder than a marker row, given a flood is exactly when evidence matters (item 6)?
2. Who runs `verify_chain` on a schedule, and where does a failure alert? Only the anchor job is scheduled in `services.py` (item 4).
3. Should the denial writer's swallowed exception (`collab.py:455-458`) increment a metric so lost audit rows are countable?
4. Is NULL `actor_member_id` for system and removed actors acceptable evidence, or should `detail.userId` be mandatory? (item 7)
