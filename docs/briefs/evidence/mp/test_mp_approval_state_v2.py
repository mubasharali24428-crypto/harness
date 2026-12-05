"""Batch 12 Q2 draft: approval states reached through the REAL flows, then every re-execution refusal.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH at the snapshot.
Stored states (migration 0035 `high_impact_state_chk`): pending, approved, rejected, invalidated,
expired, executing, completed, failed. Every state below is reached by calling the routes (or
`collab.expire_stale_approvals`), never by writing the `state` column directly.
Pins current behaviour; no production change.
"""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from harness_orchestrator import collab
from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, audit_actions, env, lead_run, new_approval, q,
)

TERMINAL = ["rejected", "expired", "invalidated", "completed", "failed"]
NOT_PENDING = ["rejected", "invalidated", "executing", "completed", "failed"]  # expired answers EXPIRED/NOT_PENDING, see below
NOT_APPROVED = ["rejected", "expired", "invalidated", "executing", "completed", "failed"]
NOT_AMENDABLE = ["rejected", "expired", "invalidated", "executing", "completed", "failed"]
NOT_EXECUTING = ["pending", "approved", "rejected", "expired", "invalidated", "completed", "failed"]


@pytest.fixture(autouse=True)
def policy(monkeypatch):
    monkeypatch.delenv("HARNESS_PILOT_TEAMS", raising=False)
    monkeypatch.delenv("HARNESS_ALLOW_SELF_APPROVAL", raising=False)


def code(r):
    return r.json()["detail"]["error"]["code"]


def run_sql(factory, sql, **kw):
    async def go():
        async with factory() as db:
            await db.execute(text(sql), kw)
            await db.commit()

    asyncio.run(go())


def state_of(f, aid):
    return q(f, "SELECT state FROM high_impact_approvals WHERE id = :i", i=aid)[0].state


def outcome_of(f, aid):
    return q(f, "SELECT outcome FROM high_impact_approvals WHERE id = :i", i=aid)[0].outcome


def decide(as_, aid, digest, approve=True, user="lead"):
    return as_(user).post(f"{P}/r1/approvals/{aid}/decision", json={"approve": approve, "digest": digest})


def claim(as_, aid, digest, user="eng2"):
    return as_(user).post(f"{P}/r1/approvals/{aid}/claim", json={"digest": digest})


def complete(as_, aid, ok, user="eng2"):
    return as_(user).post(f"{P}/r1/approvals/{aid}/complete", json={"ok": ok, "outcome": "o"})


def reach(as_, f, state):
    """Create a fresh approval and drive it to `state` with real calls. Returns the approval view."""
    a = new_approval(as_)
    aid, dg = a["id"], a["digest"]
    if state == "pending":
        pass
    elif state == "approved":
        assert decide(as_, aid, dg).status_code == 200
    elif state == "rejected":
        assert decide(as_, aid, dg, approve=False).status_code == 200
    elif state == "expired":
        run_sql(f, "UPDATE high_impact_approvals SET expires_at = :x WHERE id = :i",
                x=datetime.now(UTC) - timedelta(hours=2), i=aid)
        assert asyncio.run(collab.expire_stale_approvals(f, "r1")) == [aid]
    elif state == "invalidated":
        r = as_("lead").post(f"{P}/r1/redirect",
                             json={"kind": "scope_change", "content": "narrow it", "reason": "risk"})
        assert r.status_code == 200 and r.json()["invalidatedApprovals"] >= 1
    elif state in ("executing", "completed", "failed"):
        assert decide(as_, aid, dg).status_code == 200
        assert claim(as_, aid, dg).status_code == 200
        if state != "executing":
            assert complete(as_, aid, state == "completed").status_code == 200
    else:
        raise AssertionError(state)
    assert state_of(f, aid) == state
    return a


# ---------------------------------------------------------------- reachability of every stored state

@pytest.mark.parametrize("state", ["pending", "approved", "rejected", "expired", "invalidated",
                                   "executing", "completed", "failed"])
def test_every_stored_state_is_reachable_through_real_calls(env, state):
    """The 8 states of the CHECK constraint are all reachable without touching the column."""
    as_, f = env
    lead_run(as_)
    reach(as_, f, state)


def test_complete_with_ok_false_stores_failed_and_the_outcome(env):
    """complete(ok=False) writes `failed`, not `completed`, and keeps the outcome text."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, "executing")
    r = complete(as_, a["id"], False)
    assert r.status_code == 200 and r.json()["state"] == "failed"
    assert outcome_of(f, a["id"]) == "o"
    assert "approval.completed" in audit_actions(f)


# ---------------------------------------------------------------- no re-execution

@pytest.mark.parametrize("state", NOT_APPROVED)
def test_claim_is_refused_outside_approved_and_changes_nothing(env, state):
    """Only an approved row can start executing: every other state answers 409 NOT_APPROVED."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, state)
    n = len(audit_actions(f))
    r = claim(as_, a["id"], a["digest"])
    assert r.status_code == 409 and code(r) == "NOT_APPROVED"
    assert state_of(f, a["id"]) == state
    assert len(audit_actions(f)) == n + 1  # one authz.denied row


def test_claim_after_failed_does_not_reopen_execution(env):
    """A failed attempt stays failed: a second claim with the same digest is refused."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, "failed")
    for who in ("eng2", "lead"):
        r = claim(as_, a["id"], a["digest"], user=who)
        assert r.status_code == 409 and code(r) == "NOT_APPROVED"
    assert state_of(f, a["id"]) == "failed"


@pytest.mark.parametrize("approve", [True, False], ids=["approve", "deny"])
@pytest.mark.parametrize("state", NOT_PENDING)
def test_decide_is_refused_outside_pending_and_changes_nothing(env, state, approve):
    """A decision on a non-pending row is 409 NOT_PENDING and the stored state does not move."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, state)
    r = decide(as_, a["id"], a["digest"], approve=approve)
    assert r.status_code == 409 and code(r) == "NOT_PENDING"
    assert state_of(f, a["id"]) == state


@pytest.mark.parametrize("approve", [True, False], ids=["approve", "deny"])
def test_decide_on_an_expired_row_is_not_pending(env, approve):
    """After the sweep wrote `expired`, a decision is NOT_PENDING (EXPIRED is only for a lapsed pending row)."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, "expired")
    r = decide(as_, a["id"], a["digest"], approve=approve)
    assert r.status_code == 409 and code(r) == "NOT_PENDING"
    assert state_of(f, a["id"]) == "expired"


@pytest.mark.parametrize("ok", [True, False], ids=["ok", "not_ok"])
@pytest.mark.parametrize("state", NOT_EXECUTING)
def test_complete_is_refused_outside_executing(env, state, ok):
    """complete only moves an executing row: any other state is 409 NOT_EXECUTING, state unchanged."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, state)
    r = complete(as_, a["id"], ok)
    assert r.status_code == 409 and code(r) == "NOT_EXECUTING"
    assert state_of(f, a["id"]) == state


@pytest.mark.parametrize("state", NOT_AMENDABLE)
def test_amend_is_refused_outside_pending_and_approved(env, state):
    """Amend is allowed only on pending or approved; every other stored state is 409 NOT_AMENDABLE."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, state)
    r = as_("eng2").put(f"{P}/r1/approvals/{a['id']}", json=PROPOSAL)
    assert r.status_code == 409 and code(r) == "NOT_AMENDABLE"
    assert state_of(f, a["id"]) == state


# ---------------------------------------------------------------- sweeps and invalidation leave other states alone

@pytest.mark.parametrize("state", ["approved", "rejected", "expired", "invalidated", "executing", "completed", "failed"])
def test_expire_sweep_only_moves_pending_rows(env, state):
    """Even with a lapsed expires_at, the sweep leaves every non-pending state as it is."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, state)
    run_sql(f, "UPDATE high_impact_approvals SET expires_at = :x WHERE id = :i",
            x=datetime.now(UTC) - timedelta(hours=2), i=a["id"])
    assert asyncio.run(collab.expire_stale_approvals(f, "r1")) == []
    assert state_of(f, a["id"]) == state


@pytest.mark.parametrize("state", ["rejected", "expired", "invalidated", "executing", "completed", "failed"])
def test_scope_change_only_invalidates_pending_and_approved(env, state):
    """A scope change invalidates open requests only; terminal and executing rows keep their state."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, state)
    r = as_("lead").post(f"{P}/r1/redirect",
                         json={"kind": "scope_change", "content": "narrow it", "reason": "risk"})
    assert r.status_code == 200 and r.json()["invalidatedApprovals"] == 0
    assert state_of(f, a["id"]) == state


# ---------------------------------------------------------------- executor and expiry boundary

@pytest.mark.parametrize("who", ["boss", "view"])
@pytest.mark.parametrize("step", ["claim", "complete"])
def test_only_requester_or_leader_may_execute(env, who, step):
    """A participant who is neither the requester nor the leader cannot claim or complete."""
    as_, f = env
    lead_run(as_)
    assert as_(who).post(f"{P}/r1/join").status_code in (200, 201, 409)
    a = reach(as_, f, "approved" if step == "claim" else "executing")
    before = state_of(f, a["id"])
    r = claim(as_, a["id"], a["digest"], user=who) if step == "claim" else complete(as_, a["id"], True, user=who)
    assert (r.status_code, code(r)) == (403, "ROLE_DENIED" if who == "view" else "NOT_LEADER")
    assert state_of(f, a["id"]) == before


def test_leader_may_claim_and_complete_a_request_they_did_not_make(env):
    """The current leader is an allowed executor even when the requester is someone else."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, "approved")
    assert claim(as_, a["id"], a["digest"], user="lead").status_code == 200
    assert complete(as_, a["id"], True, user="lead").status_code == 200
    assert state_of(f, a["id"]) == "completed"


@pytest.mark.parametrize("delta_us,expect", [(-1_000_000, 200), (-1, 200), (0, 409), (1, 409), (1_000_000, 409)],
                         ids=["1s_before", "1us_before", "exactly_at", "1us_after", "1s_after"])
def test_decide_expiry_boundary_is_strict(env, monkeypatch, delta_us, expect):
    """decide needs expires_at > now: at the exact instant and later it is refused."""
    as_, f = env
    lead_run(as_)
    a = new_approval(as_)
    exp = datetime(2031, 1, 1, 12, 0, 0, 500_000, tzinfo=UTC)
    run_sql(f, "UPDATE high_impact_approvals SET expires_at = :x WHERE id = :i", x=exp, i=a["id"])
    monkeypatch.setattr(collab, "db_now", lambda: exp + timedelta(microseconds=delta_us))
    r = decide(as_, a["id"], a["digest"])
    assert r.status_code == expect
    if expect == 409:
        assert code(r) == "EXPIRED" and state_of(f, a["id"]) == "expired"


@pytest.mark.parametrize("delta_us,expect", [(-1, 200), (0, 409), (1, 409)], ids=["1us_before", "exactly_at", "1us_after"])
def test_claim_expiry_boundary_is_strict(env, monkeypatch, delta_us, expect):
    """claim also needs expires_at > now, so an approved row can expire before it is claimed."""
    as_, f = env
    lead_run(as_)
    a = reach(as_, f, "approved")
    exp = datetime(2031, 1, 1, 12, 0, 0, 500_000, tzinfo=UTC)
    run_sql(f, "UPDATE high_impact_approvals SET expires_at = :x WHERE id = :i", x=exp, i=a["id"])
    monkeypatch.setattr(collab, "db_now", lambda: exp + timedelta(microseconds=delta_us))
    r = claim(as_, a["id"], a["digest"])
    assert r.status_code == expect
    if expect == 409:
        assert code(r) == "NOT_APPROVED" and state_of(f, a["id"]) == "approved"


# ---------------------------------------------------------------- leader change

def hand_off(as_, to):
    h = as_("lead").post(f"{P}/r1/handoff", json={"toUserId": to})
    assert h.status_code == 200, h.text
    ok = as_(to).post(f"{P}/r1/handoff/{h.json()['handoffId']}", json={"accept": True})
    assert ok.status_code == 200 and ok.json()["leader"] == to


@pytest.mark.parametrize("state", ["pending", "approved", "rejected", "expired", "invalidated",
                                   "executing", "completed", "failed"])
def test_a_leader_handoff_never_changes_an_approval_state(env, state):
    """Handing the lead to someone else leaves every stored approval state exactly as it was."""
    as_, f = env
    lead_run(as_)
    assert as_("boss").post(f"{P}/r1/join").status_code in (200, 201)
    a = reach(as_, f, state)
    hand_off(as_, "boss")
    assert state_of(f, a["id"]) == state


def test_after_a_handoff_the_old_leader_cannot_decide_and_the_new_one_can(env):
    """Leadership is read at decision time: the previous leader is refused, the new leader approves."""
    as_, f = env
    lead_run(as_)
    assert as_("boss").post(f"{P}/r1/join").status_code in (200, 201)
    a = new_approval(as_)
    hand_off(as_, "boss")
    old = decide(as_, a["id"], a["digest"], user="lead")
    assert old.status_code == 403 and code(old) == "NOT_LEADER" and state_of(f, a["id"]) == "pending"
    new = decide(as_, a["id"], a["digest"], user="boss")
    assert new.status_code == 200 and state_of(f, a["id"]) == "approved"


def test_the_new_leader_can_finish_an_execution_the_old_leader_started(env):
    """An executing row started by the old leader can be completed by the new leader (executor = requester or current leader)."""
    as_, f = env
    lead_run(as_)
    assert as_("boss").post(f"{P}/r1/join").status_code in (200, 201)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    assert claim(as_, a["id"], a["digest"], user="lead").status_code == 200
    hand_off(as_, "boss")
    assert complete(as_, a["id"], True, user="boss").status_code == 200
    assert state_of(f, a["id"]) == "completed"
