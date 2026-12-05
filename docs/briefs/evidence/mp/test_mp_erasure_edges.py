"""Batch 11 P4 draft: erasure/removal cells not pinned by the existing retention suites.

Run from the snapshot's section4/tests/unit/ with PYTHONPATH pointing at the snapshot
(section1/src included for harness_identity.memberships/erasure).
"""

import asyncio

from sqlalchemy import text

from harness_identity import erasure
from harness_identity.memberships import soft_remove_seats
from harness_orchestrator import discussion, retention
from tests.unit.test_presence_support import P as PP, env as penv  # noqa: F401
from tests.unit.test_discussion_support import env as denv  # noqa: F401
from tests.unit.test_retention import NOW, env as renv  # noqa: F401


def x(env_, sql, **kw):
    async def go(db):
        await db.execute(text(sql), kw)
        await db.commit()
    env_.run(go)


def test_soft_remove_seat_keeps_the_run_roster_pin(penv):
    """pins current behaviour, not a ruling: a soft team removal does not touch run_participants."""
    penv.seat("r1", "eng2")
    x(penv, "ALTER TABLE team_members ADD COLUMN removed_at TIMESTAMP")
    x(penv, "ALTER TABLE team_members ADD COLUMN removed_user_id VARCHAR(36)")
    x(penv, "UPDATE team_members SET removed_at = NULL WHERE user_id = 'eng2'")
    before = penv.q("SELECT run_id, user_id, role FROM run_participants ORDER BY run_id, user_id")
    async def remove():
        async with penv.factory() as db:
            ids = await soft_remove_seats(db, "eng2", " AND team_id = 'team-a'")
            await db.commit()
            return ids

    removed = asyncio.run(remove())
    assert removed == ["m-eng2"]
    assert penv.q("SELECT run_id, user_id, role FROM run_participants ORDER BY run_id, user_id") == before
    seat = penv.q("SELECT user_id, removed_user_id FROM team_members WHERE id = 'm-eng2'")[0]
    assert (seat.user_id, seat.removed_user_id) == (None, "eng2")


def test_erasure_table_lists_pin():
    """pins current behaviour, not a ruling: presence/inbox are purged, collab evidence is kept."""
    purged = dict(erasure.PURGE_BY_USER)
    assert purged["presence_records"] == "user_id"
    assert purged["notification_inbox"] == "user_id"
    assert "participant_prefs" in purged
    assert "run_participants" in erasure.KEPT
    assert "control_leases" in erasure.KEPT
    assert "comment_reactions" in erasure.KEPT
    assert "audit_log" not in purged and "audit_log" not in erasure.KEPT


def test_heartbeat_purges_presence_rows_older_than_retention_pin(penv):
    """pins current behaviour, not a ruling: an expired row older than 24 h is deleted on heartbeat."""
    penv.seat("r1", "eng2")
    x(penv, "INSERT INTO presence_records (scope_kind, scope_id, team_id, user_id, device_id,"
           " state, last_seen, expires_at) VALUES ('run','r1','team-a','eng2','old','online',"
           " '2020-01-01 00:00:00','2020-01-02 00:00:00')")
    assert penv.q("SELECT 1 FROM presence_records WHERE device_id = 'old'") != []
    assert penv.beat("eng2").status_code == 200
    assert penv.q("SELECT 1 FROM presence_records WHERE device_id = 'old'") == []


def test_discussion_retention_blanks_body_and_revisions_pin(denv):
    """pins current behaviour, not a ruling: purge_expired blanks text but keeps the row."""
    cid = denv.post("lead", "run", "r1", "long-lived text")["id"]
    denv.as_("boss").put("/api/v1/orchestrator/discussion-settings", json={"retentionDays": 1})
    denv.tick(days=2)
    assert asyncio.run(discussion.purge_expired(denv.factory)) == 1
    row = denv.q("SELECT state, body FROM comments WHERE id = :i", i=cid)[0]
    assert row.state == "visible" and row.body == ""
    assert all(r.body == "" for r in denv.q(
        "SELECT body FROM comment_revisions WHERE comment_id = :i", i=cid))


def test_section4_retention_clears_final_approval_diff_pin(renv):
    """pins current behaviour, not a ruling: a purged run loses final approval diffs, not rows."""
    factory, ws, sess = renv

    async def seed():
        async with factory() as db:
            await db.execute(text(
                "INSERT INTO high_impact_approvals (id, run_id, state, diff, created_at)"
                " VALUES ('a1','old-stopped','completed','secret diff', :t)"), {"t": NOW})
            await db.commit()

    async def row():
        async with factory() as db:
            return (await db.execute(text(
                "SELECT state, diff FROM high_impact_approvals WHERE id = 'a1'"))).first()

    asyncio.run(seed())
    out = asyncio.run(retention.purge(factory, ws, sess, days=1, apply=True, now=NOW))
    assert "old-stopped" in out["runs"]
    got = asyncio.run(row())
    assert (got.state, got.diff) == ("completed", "")
