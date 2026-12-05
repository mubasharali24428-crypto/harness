"""Batch 11 P2 draft: untested cells of the approval state machine.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Pins current behavior; no production change.
"""

import asyncio

import pytest
from harness_contracts.roles import Principal, Role
from sqlalchemy import text

from harness_orchestrator import collab
from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, audit_actions, env, lead_run, new_approval, q,
)


@pytest.fixture(autouse=True)
def policy(monkeypatch):
    monkeypatch.delenv("HARNESS_PILOT_TEAMS", raising=False)
    monkeypatch.delenv("HARNESS_ALLOW_SELF_APPROVAL", raising=False)


def code(r):
    return r.json()["detail"]["error"]["code"]


def update(factory, sql, **kw):
    async def go():
        async with factory() as db:
            await db.execute(text(sql), kw)
            await db.commit()

    asyncio.run(go())


def set_state(factory, aid, state):
    update(factory, "UPDATE high_impact_approvals SET state = :s WHERE id = :i", s=state, i=aid)


def decide(as_, aid, digest):
    return as_("lead").post(
        f"{P}/r1/approvals/{aid}/decision", json={"approve": True, "digest": digest}
    )


def test_amend_after_rejection_is_refused(env):
    """A rejected approval is terminal for amendment (409 NOT_AMENDABLE)."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    set_state(f, a["id"], "rejected")
    r = as_("eng2").put(f"{P}/r1/approvals/{a['id']}", json=PROPOSAL)
    assert r.status_code == 409 and code(r) == "NOT_AMENDABLE"


def test_decide_on_invalidated_approval_is_not_pending(env):
    """Deciding an invalidated row is a coded refusal, not a state change."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    set_state(f, a["id"], "invalidated")
    before = len(audit_actions(f))
    r = decide(as_, a["id"], a["digest"])
    assert r.status_code == 409 and code(r) == "NOT_PENDING"
    assert len(audit_actions(f)) == before + 1  # authz.denied


def test_complete_after_completed_is_not_executing(env):
    """Completing an already completed row is refused with NOT_EXECUTING."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    set_state(f, a["id"], "completed")
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/complete", json={"ok": True})
    assert r.status_code == 409 and code(r) == "NOT_EXECUTING"


def test_second_claim_is_refused_with_not_approved(env):
    """A row already in executing cannot be claimed again."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    assert as_("eng2").post(
        f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]}
    ).status_code == 200
    second = as_("eng2").post(
        f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]}
    )
    assert second.status_code == 409 and code(second) == "NOT_APPROVED"


def test_expire_sweep_leaves_an_approved_row_untouched(env):
    """The TTL sweep only moves pending rows; an approved row stays approved."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    update(factory=f, sql="UPDATE high_impact_approvals SET expires_at = '2000-01-01 00:00:00'"
                " WHERE id = :i", i=a["id"])
    expired = asyncio.run(collab.expire_stale_approvals(f, "r1"))
    assert expired == []
    assert q(f, "SELECT state FROM high_impact_approvals WHERE id = :i", i=a["id"])[0].state == "approved"


def test_invalidate_leaves_an_executing_row_untouched(env):
    """A scope-change invalidation does not touch a row already executing."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    assert as_("eng2").post(
        f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]}
    ).status_code == 200

    async def go():
        async with f() as db:
            who = Principal(userId="lead", teamId="team-a", role=Role.ENGINEER)
            n = await collab._invalidate(db, who, "r1", "scope_change: test")
            await db.commit()
            return n

    assert asyncio.run(go()) == 0
    assert q(f, "SELECT state FROM high_impact_approvals WHERE id = :i", i=a["id"])[0].state == "executing"


def test_requester_leaving_does_not_change_the_approval(env):
    """A requester leaving the roster leaves their pending approval and its digest intact."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    update(f, "DELETE FROM run_participants WHERE run_id = 'r1' AND user_id = 'eng2'")
    row = q(f, "SELECT state, digest FROM high_impact_approvals WHERE id = :i", i=a["id"])[0]
    assert (row.state, row.digest) == ("pending", a["digest"])


def test_leader_change_after_approval_does_not_invalidate_the_digest(env):
    """A handoff after approval changes no bytes, so the claimed digest still matches."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    h = as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    assert as_("eng2").post(f"{P}/r1/handoff/{h}", json={"accept": True}).status_code == 200
    claimed = as_("eng2").post(
        f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]}
    )
    assert claimed.status_code == 200
