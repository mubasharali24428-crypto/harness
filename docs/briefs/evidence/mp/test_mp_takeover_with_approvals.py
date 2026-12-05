"""Gap-closing draft G6 (batch 15 T5 hole): a takeover of the control lease while approvals and handoffs are open.

Copy to the snapshot's section4/tests/unit/. Uses test_control.py's `ctl` fixture (real migration 0043, frozen clock, collab +
control routes, presence tables) and the REAL routes for requests, decisions, claims and completions. The holder (`lead`) goes quiet
(no presence row) and 61 s after the last renewal `eng3` takes the lease over (control.py:119-134, 374-412). Pins CURRENT behaviour;
no ruling.
"""

import asyncio

from sqlalchemy import text

from tests.unit.test_collab_backend import PROPOSAL
from tests.unit.test_control import C, audit, ctl, hold, join, q  # noqa: F401


def code(r):
    return r.json()["detail"]["error"]["code"]


def new_request(as_, user="eng2"):
    r = as_(user).post(f"{C}/r1/approvals", json=PROPOSAL)
    assert r.status_code == 201, r.text
    return r.json()


def decide(as_, a, user, approve=True):
    return as_(user).post(f"{C}/r1/approvals/{a['id']}/decision", json={"approve": approve, "digest": a["digest"]})


def claim(as_, a, user):
    return as_(user).post(f"{C}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]})


def complete(as_, a, user):
    return as_(user).post(f"{C}/r1/approvals/{a['id']}/complete", json={"ok": True, "outcome": "o"})


def astate(f, a):
    return q(f, "SELECT state FROM high_impact_approvals WHERE id = :i", i=a["id"])[0].state


def leader(as_):
    return as_("lead").get(f"{C}/r1/participants").json()["leader"]


def takeover(as_):
    """lead holds, goes quiet; 61 s later eng3 acquires."""
    as_.clock.advance(61)
    r = as_("eng3").post(f"{C}/r1/control/acquire")
    assert r.status_code == 200 and r.json()["takeover"] is True, r.text
    assert leader(as_) == "eng3"


def setup(as_):
    hold(as_)
    join(as_, "eng2", "eng3")


def test_pending_request_survives_a_takeover_and_only_the_new_leader_can_decide(ctl):
    as_, f = ctl
    setup(as_)
    a = new_request(as_)
    takeover(as_)
    assert astate(f, a) == "pending"
    old = decide(as_, a, "lead")
    assert old.status_code == 403 and code(old) == "NOT_LEADER"
    new = decide(as_, a, "eng3")
    assert new.status_code == 200 and astate(f, a) == "approved"


def test_approved_unclaimed_request_can_be_claimed_by_requester_or_new_leader_not_the_old_leader(ctl):
    as_, f = ctl
    setup(as_)
    a = new_request(as_)
    assert decide(as_, a, "lead").status_code == 200
    takeover(as_)
    assert astate(f, a) == "approved"
    old = claim(as_, a, "lead")
    assert old.status_code == 403 and code(old) == "NOT_LEADER"
    assert claim(as_, a, "eng2").status_code == 200  # the requester is always an executor
    assert astate(f, a) == "executing"


def test_executing_row_started_by_the_old_leader_can_be_finished_only_by_requester_or_new_leader(ctl):
    """lead claims as the then-leader; after the takeover lead is nobody: the old leader cannot complete it."""
    as_, f = ctl
    setup(as_)
    a = new_request(as_)
    assert decide(as_, a, "lead").status_code == 200
    assert claim(as_, a, "lead").status_code == 200
    takeover(as_)
    assert astate(f, a) == "executing"
    old = complete(as_, a, "lead")
    assert old.status_code == 403 and code(old) == "NOT_LEADER"
    assert astate(f, a) == "executing"
    assert complete(as_, a, "eng3").status_code == 200
    assert astate(f, a) == "completed"


def test_requester_can_finish_an_executing_row_after_the_takeover(ctl):
    as_, f = ctl
    setup(as_)
    a = new_request(as_)
    assert decide(as_, a, "lead").status_code == 200
    assert claim(as_, a, "eng2").status_code == 200
    takeover(as_)
    assert complete(as_, a, "eng2").status_code == 200 and astate(f, a) == "completed"


def test_requester_who_takes_the_lease_cannot_approve_their_own_request(ctl):
    """eng2 takes over from the quiet leader; self-approval is still refused (SELF_APPROVAL), so eng3 must decide."""
    as_, f = ctl
    hold(as_)
    join(as_, "eng2", "eng3")
    a = new_request(as_)
    as_.clock.advance(61)
    assert as_("eng2").post(f"{C}/r1/control/acquire").status_code == 200
    own = decide(as_, a, "eng2")
    assert own.status_code == 403 and code(own) == "SELF_APPROVAL"
    assert astate(f, a) == "pending"


def test_a_pending_handoff_of_the_old_leader_is_cancelled_by_the_takeover(ctl):
    as_, f = ctl
    setup(as_)
    h = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    takeover(as_)
    assert q(f, "SELECT state FROM run_handoffs WHERE id = :i", i=h)[0].state == "cancelled"
    assert as_("eng2").post(f"{C}/r1/handoff/{h}", json={"accept": True}).status_code in (404, 409)
    assert leader(as_) == "eng3"


def test_a_takeover_writes_control_rows_and_no_approval_rows(ctl):
    as_, f = ctl
    setup(as_)
    a = new_request(as_)
    before = [r.action for r in q(f, "SELECT action FROM audit_log ORDER BY seq")]
    takeover(as_)
    added = [r.action for r in q(f, "SELECT action FROM audit_log ORDER BY seq")][len(before):]
    assert added == ["control.acquired"] and not any(x.startswith("approval.") for x in added)
    assert audit(f, "control.acquired")[-1]["takeover"] == "holder_disconnected"
    assert astate(f, a) == "pending"


def test_old_leader_who_is_the_requester_can_still_complete_after_a_later_takeover(ctl):
    """The executor check (collab.py:1170-1173) is requester-or-leader; losing the lease does not remove
    the requester half. lead files the request, hands leadership to eng2 so it can be approved, claims as
    requester, then eng3 takes over from eng2."""
    as_, f = ctl
    hold(as_)
    join(as_, "eng2", "eng3")
    a = new_request(as_, "lead")
    h = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    assert as_("eng2").post(f"{C}/r1/handoff/{h}", json={"accept": True}).status_code == 200
    assert decide(as_, a, "eng2").status_code == 200
    assert claim(as_, a, "lead").status_code == 200  # requester, not leader
    as_.clock.advance(61)
    assert as_("eng3").post(f"{C}/r1/control/acquire").status_code == 200
    assert complete(as_, a, "lead").status_code == 200 and astate(f, a) == "completed"
    assert complete(as_, a, "eng3").status_code == 409 and code(
        complete(as_, a, "eng3")) == "NOT_EXECUTING"


def test_a_late_completion_race_after_takeover_is_still_guarded(ctl):
    """A second completion after the new leader completed is NOT_EXECUTING, not a silent success."""
    as_, f = ctl
    setup(as_)
    a = new_request(as_)
    assert decide(as_, a, "lead").status_code == 200
    assert claim(as_, a, "eng2").status_code == 200
    takeover(as_)
    assert complete(as_, a, "eng3").status_code == 200
    assert complete(as_, a, "eng2").status_code == 409 and code(
        complete(as_, a, "eng2")) == "NOT_EXECUTING"


# ---------------------------------------------------------------- presence off: only the lease expiry frees the run

def set_mode(f, mode):
    async def go():
        async with f() as db:
            await db.execute(text("INSERT INTO team_presence_settings (team_id,mode,stale_seconds,max_participants)"
                                  " VALUES ('team-a',:m,90,20)"), {"m": mode})
            await db.commit()

    asyncio.run(go())


def test_with_presence_off_a_quiet_leader_holds_the_run_until_the_lease_lapses(ctl):
    """No takeover with mode off (batch 15 T5); the lease ends only at its expiry: 899 s refused, 900 s free (expires_at <= now)."""
    as_, f = ctl
    setup(as_)
    set_mode(f, "off")
    as_.clock.advance(899)
    r = as_("eng3").post(f"{C}/r1/control/acquire")
    assert r.status_code == 409 and code(r) == "LEASE_HELD"
    as_.clock.advance(1)  # 900 s after the last renewal
    free = as_("eng3").post(f"{C}/r1/control/acquire")
    assert free.status_code == 200 and free.json()["takeover"] is False
    assert any(r.action == "control.expired" for r in q(f, "SELECT action FROM audit_log"))
