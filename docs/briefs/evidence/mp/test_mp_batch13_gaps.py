"""Batch 14 S1 draft: close the reviewer's batch 13 gaps.

Run from the snapshot's section4/tests/unit/ with PYTHONPATH at the snapshot. The
b13 drafts are also copied into that directory so their fixtures can be imported.
No state column is written; states are reached through real routes. No ruling.
"""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from harness_orchestrator import collab
from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, audit_actions, env, lead_run, new_approval, q,
)
from tests.unit.test_control import C, audit, ctl, hold, join  # noqa: F401
from tests.unit.test_mp_approval_leave_lapse import env as leave_env  # noqa: F401
from tests.unit.test_mp_session_workspace_scope import env as scope_env  # noqa: F401

T0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)


def code(r):
    return r.json()["detail"]["error"]["code"]


def state(f, aid):
    return q(f, "SELECT state FROM high_impact_approvals WHERE id = :i", i=aid)[0].state


@pytest.fixture()
def inside_ttl(env, monkeypatch):
    """Approved row, frozen clock 10 minutes in (inside the 3600 s TTL)."""
    as_, f = env
    clock = {"t": T0}
    monkeypatch.setattr(collab, "db_now", lambda: clock["t"])
    lead_run(as_)
    a = new_approval(as_)
    assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                            json={"approve": True, "digest": a["digest"]}).status_code == 200
    clock["t"] = T0 + timedelta(minutes=10)
    return as_, f, a, clock


def test_approved_decide_deny_is_not_pending_inside_ttl(inside_ttl):
    """approved x decide deny: 409 NOT_PENDING, one audit row, state unchanged."""
    as_, f, a, clock = inside_ttl
    before = len(audit_actions(f))
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                         json={"approve": False, "digest": a["digest"]})
    assert r.status_code == 409 and code(r) == "NOT_PENDING"
    assert state(f, a["id"]) == "approved"
    assert len(audit_actions(f)) == before + 1


def test_claim_again_inside_ttl_is_refused_by_state(inside_ttl):
    """Within the TTL, a second claim is refused because state is executing, not because it expired."""
    as_, f, a, clock = inside_ttl
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/claim",
                            json={"digest": a["digest"]}).status_code == 200
    before = len(audit_actions(f))
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]})
    assert r.status_code == 409 and code(r) == "NOT_APPROVED"
    assert state(f, a["id"]) == "executing"
    assert len(audit_actions(f)) == before + 1


@pytest.mark.parametrize("actor", ["eng2", "lead", "boss"], ids=["requester", "leader", "third"])
def test_claim_again_inside_ttl_all_actors(inside_ttl, actor):
    """All three actors are refused by the state guard inside the TTL."""
    as_, f, a, clock = inside_ttl
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/claim",
                            json={"digest": a["digest"]}).status_code == 200
    r = as_(actor).post(f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]})
    assert r.status_code in (403, 409) and code(r) in ("NOT_LEADER", "NOT_APPROVED")


def test_complete_twice_inside_ttl_is_refused_on_second_call(inside_ttl):
    """On a completed row inside the TTL, complete is refused by state."""
    as_, f, a, clock = inside_ttl
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/claim",
                            json={"digest": a["digest"]}).status_code == 200
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/complete",
                            json={"ok": True}).status_code == 200
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/complete", json={"ok": True})
    assert r.status_code == 409 and code(r) == "NOT_EXECUTING"
    assert state(f, a["id"]) == "completed"


def test_decide_after_rejection_inside_ttl_is_not_pending(inside_ttl):
    """On a rejected row inside the TTL, decide is refused by state."""
    as_, f, a, clock = inside_ttl
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                         json={"approve": True, "digest": a["digest"]})
    assert r.status_code == 409 and code(r) == "NOT_PENDING"


def _handoff(f, hid):
    return q(f, "SELECT state FROM run_handoffs WHERE id = :i", i=hid)[0].state


def test_leaver_cancels_a_pending_handoff_addressed_to_them(leave_env):
    """pins current behaviour: a recipient leaving cancels only their own pending handoff."""
    as_, f = leave_env
    as_("lead").post(f"{C}/r1/leader")
    as_("eng2").post(f"{C}/r1/join")
    h = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    assert _handoff(f, h) == "pending"
    assert as_("eng2").post(f"{C}/r1/participation/leave").status_code == 200
    assert _handoff(f, h) == "cancelled"


def test_other_leaver_does_not_cancel_someone_elses_handoff(leave_env):
    """pins current behaviour: an unrelated departure leaves another's handoff pending."""
    as_, f = leave_env
    as_("lead").post(f"{C}/r1/leader")
    as_("eng2").post(f"{C}/r1/join")
    as_("eng3").post(f"{C}/r1/join")
    h = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    assert as_("eng3").post(f"{C}/r1/participation/leave").status_code == 200
    assert _handoff(f, h) == "pending"


def test_control_request_by_non_participant_and_participant(ctl):
    """pins current behaviour: control/request does not call join (unlike acquire)."""
    as_, f = ctl
    hold(as_)  # a holder is required: otherwise CONTROL_FREE
    before = len(audit(f, "authz.denied"))
    r1 = as_("eng2").post(f"{C}/r1/control/request", json={"goal": "x"})
    r2 = as_("boss").post(f"{C}/r1/control/request", json={"goal": "x"})
    assert (r1.status_code, r2.status_code) == (200, 200)
    assert len(q(f, "SELECT id FROM control_requests WHERE run_id='r1'")) == 2
    assert len(audit(f, "authz.denied")) == before


def test_cross_team_admin_cannot_read_team_b_session(scope_env):
    """pins current behaviour: a team-A admin gets 404 on a team-B session."""
    env_ = scope_env
    env_.who["t"] = "team-a"
    env_.as_("boss")
    r = env_.client.get("/api/v1/orchestrator/sessions/sb/comments")
    assert r.status_code == 404 and r.json()["detail"]["error"]["code"] == "NOT_FOUND"


def test_executing_row_does_not_hold_the_engine_gate(inside_ttl):
    """pins current behaviour: pending_approval is None for executing; retention still treats it open."""
    as_, f, a, clock = inside_ttl
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/claim",
                            json={"digest": a["digest"]}).status_code == 200
    gate = asyncio.run(collab.pending_approval(f, "r1"))
    assert gate is None
    from harness_orchestrator import retention
    assert "executing" in retention._OPEN
