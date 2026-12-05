"""Batch 12 Q3 draft: a team member is soft-removed while a run is live. Pins CURRENT behaviour only.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH at the snapshot
(including section1/src). The removal is the REAL `memberships.soft_remove_seats`
(section1/src/harness_identity/memberships.py:37-52): it sets `removed_at`, copies the id to
`removed_user_id` and sets `team_members.user_id = NULL`. It does not touch run_participants,
control_leases, run_handoffs, high_impact_approvals or presence/pref rows. The removed person's own
sessions are deleted by the real removal route (section1/tests/test_member_soft_remove.py:31-66), so
their token cannot reach these routes; the fixture here overrides the principal for the OTHER users.
"""

import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import text

from harness_identity import memberships
from harness_orchestrator import collab
from tests.unit.test_control import C, ctl, q, sql  # noqa: F401
from tests.unit.test_collab_backend import PROPOSAL


def code(r):
    return r.json()["detail"]["error"]["code"]


def soft_remove(factory, user):
    async def go():
        async with factory() as db:
            have = {r[1] for r in (await db.execute(text("PRAGMA table_info(team_members)"))).all()}
            for col, ddl in (("removed_at", "TIMESTAMP"), ("removed_user_id", "VARCHAR(36)")):
                if col not in have:
                    await db.execute(text(f"ALTER TABLE team_members ADD COLUMN {col} {ddl}"))
            ids = await memberships.soft_remove_seats(db, user)
            await db.commit()
            return ids

    return asyncio.run(go())


def seat(factory, user):
    return q(factory, "SELECT user_id, removed_user_id FROM team_members WHERE id = :i", i=f"m-{user}")[0]


def leader_setup(as_):
    assert as_("lead").post(f"{C}/r1/leader").status_code == 200
    assert as_("eng2").post(f"{C}/r1/join").status_code == 200
    assert as_("eng3").post(f"{C}/r1/join").status_code == 200


# ---------------------------------------------------------------- the removal itself

def test_soft_remove_nulls_the_seat_and_nothing_else(ctl):
    """The seat loses its user id; run rows keep the old id (no cascade into run tables)."""
    as_, f = ctl
    leader_setup(as_)
    assert soft_remove(f, "lead") == ["m-lead"]
    s = seat(f, "lead")
    assert s.user_id is None and s.removed_user_id == "lead"
    assert q(f, "SELECT role FROM run_participants WHERE user_id = 'lead'")[0].role == "leader"
    assert q(f, "SELECT holder_user_id FROM control_leases")[0].holder_user_id == "lead"


# ---------------------------------------------------------------- (a) the removed user leads the run

def test_removed_leader_is_still_listed_as_leader_until_the_lease_lapses(ctl):
    """Roster keeps naming the removed person as leader; nobody else can claim while the lease is live."""
    as_, f = ctl
    leader_setup(as_)
    soft_remove(f, "lead")
    roster = as_("eng2").get(f"{C}/r1/participants").json()
    assert roster["leader"] == "lead"
    r = as_("eng2").post(f"{C}/r1/leader")
    assert r.status_code == 409 and code(r) == "LEADER_EXISTS"
    r = as_("eng2").post(f"{C}/r1/redirect", json={"kind": "scope_change", "content": "x", "reason": "r"})
    assert r.status_code == 403 and code(r) == "NOT_LEADER"
    g = as_("eng2").post(f"{C}/r1/redirect", json={"kind": "guidance", "content": "x"})
    assert g.status_code == 200  # plain guidance from any participant is allowed meanwhile


def test_removed_leader_blocks_decisions_for_the_whole_lease_ttl_then_the_run_frees_itself(ctl):
    """Default lease is 900 s: before it lapses a request cannot be decided by anyone else; after it, a new leader can claim."""
    as_, f = ctl
    leader_setup(as_)
    a = as_("eng2").post(f"{C}/r1/approvals", json=PROPOSAL).json()
    soft_remove(f, "lead")
    ttl = collab.lease_ttl().total_seconds()
    assert ttl == 900
    as_.clock.advance(ttl - 1)
    d = as_("eng3").post(f"{C}/r1/approvals/{a['id']}/decision", json={"approve": True, "digest": a["digest"]})
    assert d.status_code == 403 and code(d) == "NOT_LEADER"
    as_.clock.advance(2)
    assert as_("eng3").get(f"{C}/r1/participants").json()["leader"] is None
    assert any(r.action == "control.expired" for r in q(f, "SELECT action FROM audit_log"))
    assert as_("eng3").post(f"{C}/r1/leader").status_code == 200
    d = as_("eng3").post(f"{C}/r1/approvals/{a['id']}/decision", json={"approve": True, "digest": a["digest"]})
    assert d.status_code == 200


def test_removed_leaders_pending_handoff_is_cancelled_when_the_lease_lapses(ctl):
    """A handoff the removed leader had offered is cancelled by the lease expiry (control.expired)."""
    as_, f = ctl
    leader_setup(as_)
    hid = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    soft_remove(f, "lead")
    as_.clock.advance(901)
    assert as_("eng2").get(f"{C}/r1/participants").json()["pendingHandoff"] is None
    assert q(f, "SELECT state FROM run_handoffs WHERE id = :i", i=hid)[0].state == "cancelled"


# ---------------------------------------------------------------- (b) other rows of the removed user

def test_handoff_offered_to_a_removed_user_blocks_new_handoffs_until_the_lease_lapses(ctl):
    """A pending handoff addressed to the removed person cannot be accepted by them and the
    proposer cannot withdraw it, so a second handoff is refused until expiry cancels it."""
    as_, f = ctl
    leader_setup(as_)
    hid = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    soft_remove(f, "eng2")
    again = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng3"})
    assert again.status_code == 409 and code(again) == "HANDOFF_PENDING"
    wrong = as_("lead").post(f"{C}/r1/handoff/{hid}", json={"accept": False})
    assert wrong.status_code == 403
    assert as_("lead").get(f"{C}/r1/participants").json()["pendingHandoff"]["to"] == "eng2"
    as_.clock.advance(901)
    assert as_("lead").get(f"{C}/r1/participants").json()["pendingHandoff"] is None


def test_handoff_to_a_removed_user_cannot_be_started_after_removal_only_if_row_is_gone(ctl):
    """request_handoff looks the recipient up in team_members by user id; after soft removal that
    lookup finds nothing, so a NEW handoff to the removed person is refused with BAD_RECIPIENT."""
    as_, f = ctl
    leader_setup(as_)
    soft_remove(f, "eng2")
    r = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"})
    assert r.status_code == 422 and code(r) == "BAD_RECIPIENT"


def test_pending_approval_of_a_removed_requester_can_still_be_decided_and_run(ctl):
    """The request keeps its requester id; the leader can approve, claim and complete it."""
    as_, f = ctl
    leader_setup(as_)
    a = as_("eng2").post(f"{C}/r1/approvals", json=PROPOSAL).json()
    soft_remove(f, "eng2")
    assert q(f, "SELECT state FROM high_impact_approvals")[0].state == "pending"
    assert as_("lead").post(f"{C}/r1/approvals/{a['id']}/decision",
                            json={"approve": True, "digest": a["digest"]}).status_code == 200
    assert as_("lead").post(f"{C}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]}).status_code == 200
    assert as_("lead").post(f"{C}/r1/approvals/{a['id']}/complete", json={"ok": True, "outcome": "o"}).status_code == 200
    row = q(f, "SELECT state, requester_user_id FROM high_impact_approvals")[0]
    assert (row.state, row.requester_user_id) == ("completed", "eng2")


def test_removed_user_stays_on_the_roster_with_their_old_role(ctl):
    """run_participants is not touched by removal: the roster still lists the removed user."""
    as_, f = ctl
    leader_setup(as_)
    soft_remove(f, "eng2")
    users = [p["userId"] for p in as_("lead").get(f"{C}/r1/participants").json()["participants"]]
    assert "eng2" in users


def test_removed_user_participant_row_counts_against_capacity(ctl):
    """capacity_ok counts roster rows, so a removed person's row still occupies a seat."""
    as_, f = ctl
    leader_setup(as_)
    before = q(f, "SELECT count(*) AS n FROM run_participants")[0].n
    soft_remove(f, "eng2")
    assert q(f, "SELECT count(*) AS n FROM run_participants")[0].n == before


def test_removed_user_presence_rows_are_not_deleted_by_removal(ctl):
    """Removal does not delete presence_records (only erasure does, erasure.py:35)."""
    as_, f = ctl
    leader_setup(as_)
    sql(f, "INSERT INTO presence_records (scope_kind, scope_id, team_id, user_id, device_id, state,"
           " last_seen, expires_at) VALUES ('run','r1','team-a','eng2','d1','active',"
           "'2030-01-01 12:00:00','2030-01-01 13:00:00')")
    soft_remove(f, "eng2")
    assert q(f, "SELECT count(*) AS n FROM presence_records WHERE user_id = 'eng2'")[0].n == 1


# ---------------------------------------------------------------- (d) re-adding

def test_a_removed_person_who_is_seated_again_gets_the_old_run_role_back(ctl):
    """Re-seating (a new team_members row with the same user id) restores access to the run roles
    still stored in run_participants: the old leader row is leader again once the lease is live."""
    as_, f = ctl
    leader_setup(as_)
    soft_remove(f, "eng2")
    sql(f, "INSERT INTO team_members (id, team_id, user_id, role) VALUES ('m-eng2-again','team-a','eng2','engineer')")
    assert as_("eng2").get(f"{C}/r1/participants").status_code == 200
    users = {p["userId"]: p["role"] for p in as_("lead").get(f"{C}/r1/participants").json()["participants"]}
    assert users["eng2"] == "participant"


def test_a_removed_leader_who_is_seated_again_before_the_lease_lapses_is_leader_again(ctl):
    """The lease row and the leader role were never removed, so re-seating inside the TTL gives
    leadership back with no claim and no audit row."""
    as_, f = ctl
    leader_setup(as_)
    soft_remove(f, "lead")
    sql(f, "INSERT INTO team_members (id, team_id, user_id, role) VALUES ('m-lead-again','team-a','lead','engineer')")
    assert as_("lead").get(f"{C}/r1/participants").json()["leader"] == "lead"
    r = as_("lead").post(f"{C}/r1/redirect", json={"kind": "guidance", "content": "back"})
    assert r.status_code == 200
