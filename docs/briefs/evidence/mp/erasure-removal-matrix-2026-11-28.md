# Erasure and removal effects on multiplayer data — 2026-11-28 (P4)

Snapshot `0c5a064b`. File:line refers to the snapshot; `E` in a cell means
`section1/src/harness_identity/erasure.py`. NOT FOUND means I found no code path for that
(table, event) pair, not that the behavior is absent. No ruling is made here.

| Table | Member removed from team | User erased | Run deleted | Retention purge |
|-|-|-|-|-|
| run_participants | KEPT by policy (erasure.py:62); soft-remove only edits team_members (memberships.py:37-52) | KEPT, opaque id only (erasure.py:62) | NOT FOUND — no run-delete route; retention.py:68-151 does not delete this table | NOT FOUND — retention.py:68-151 leaves roster rows |
| control_leases | KEPT (erasure.py:60) | KEPT (erasure.py:60); release path control.py:211 is not erasure | NOT FOUND | NOT FOUND — expiry is per read (collab.py:360-390) |
| run_handoffs | NOT FOUND | NOT FOUND — not in PURGE_BY_USER or KEPT (erasure.py:25-63) | NOT FOUND | only pending handoffs cancelled on lease expiry (collab.py:380) |
| high_impact_approvals | NOT FOUND | row KEPT; approval search docs deleted by deletion request (exports.py:1218-1236) | diff cleared for final states (retention.py:132-138) | same (retention.py:132-138) |
| comments | NOT FOUND — soft-remove only edits team_members | authored content removed by part 50 deletion (erasure.py:56; exports.py:1151-1168) | NOT FOUND | body/revisions blanked (discussion.py:1045-1084) |
| comment_reactions | NOT FOUND | subject's reactions deleted (exports.py:1188-1196) | NOT FOUND | NOT FOUND — discussion.purge_expired only touches comments/revisions |
| presence_records | NOT FOUND | DELETE by user_id (erasure.py:35) | NOT FOUND | rows expired >24 h deleted on next heartbeat (presence.py:332-337) |
| notification_inbox | NOT FOUND | DELETE by user_id (erasure.py:32) | NOT FOUND | read/dismissed rows deleted (notify.py:370-388) |
| audit_log | NOT FOUND | prior rows kept; account.erased added (erasure.py:133-134) | NOT FOUND | NOT FOUND |

Table rows = 9 tables x 4 events = **36 cells**. Existing coverage: `test_account_erasure.py:143-247`, `test_exports_deletion.py:136-246`, `test_retention.py:117-235`, `test_retention_holds_s8.py:12`, `test_discussion_flows.py:301,329`, `test_notify.py:515,550`, `test_presence.py:75`.
