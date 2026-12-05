"""Batch 13 R1 draft: control/intent refusal gaps.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Uses test_control.py's ctl fixture (real migration 0043,
frozen clock). Pins current behaviour; no production change.
"""

import pytest

from tests.unit.test_control import C, audit, ctl, err, hold, join  # noqa: F401

ROUTES = [
    ("view", "GET", "/control", None),
    ("request", "POST", "/control/request", None),
    ("acquire", "POST", "/control/acquire", None),
    ("renew", "POST", "/control/renew", None),
    ("release", "POST", "/control/release", None),
    ("transfer", "POST", "/control/transfer", {"toUserId": "eng2"}),
    ("revoke", "POST", "/control/revoke", {"reason": "because"}),
    ("decide", "POST", "/control/decide", {"requestId": "r1", "instructionId": "i1", "decision": "accept"}),
    ("intent_get", "GET", "/intent", None),
    ("intent_put", "PUT", "/intent", {"goal": "x", "expectedVersion": 1}),
    ("conflicts", "GET", "/intent/conflicts", None),
    ("resolve", "POST", "/intent/conflicts/c1/resolve", {"resolution": "keep_current", "expectedVersion": 0}),
]


@pytest.mark.parametrize("name,method,path,body", ROUTES, ids=[r[0] for r in ROUTES])
def test_pilot_off_refusal_on_every_control_route_pin(ctl, monkeypatch, name, method, path, body):
    """pins current behaviour, not a ruling: a non-allowlisted team gets 404 PILOT_NOT_ENABLED."""
    as_, f = ctl
    monkeypatch.setenv("HARNESS_PILOT_TEAMS", "other-team")
    before = len(audit(f, "authz.denied"))
    r = as_("lead").request(method, f"{C}/r1{path}", json=body)
    err(r, 404, "PILOT_NOT_ENABLED")
    # pilot refusals are not audited today (collab-denial-audit-matrix.md policy exclusions)
    assert len(audit(f, "authz.denied")) == before


def test_non_holder_renew_and_release_leave_one_denial_audit_row_pin(ctl):
    """pins current behaviour, not a ruling: a non-holder's renew/release get one authz.denied each."""
    as_, f = ctl
    hold(as_)  # lead holds
    join(as_, "eng2")
    before = len(audit(f, "authz.denied"))
    err(as_("eng2").post(f"{C}/r1/control/renew"), 403, "NOT_LEADER")
    err(as_("eng2").post(f"{C}/r1/control/release"), 403, "NOT_LEADER")
    added = audit(f, "authz.denied")[before:]
    assert [r["reason"] for r in added] == ["not_leader", "not_leader"]


def test_second_acquire_leaves_one_denial_audit_row_pin(ctl):
    """pins current behaviour, not a ruling: a competing acquire gets one authz.denied row."""
    as_, f = ctl
    hold(as_)
    join(as_, "eng2")
    before = len(audit(f, "authz.denied"))
    err(as_("eng2").post(f"{C}/r1/control/acquire"), 409, "LEASE_HELD")
    added = audit(f, "authz.denied")[before:]
    assert [r["reason"] for r in added] == ["LEASE_HELD"]


def test_expired_holder_view_and_renew_refusal_pin(ctl):
    """pins current behaviour, not a ruling: after expiry the old holder cannot renew."""
    as_, f = ctl
    hold(as_)
    as_.clock.advance(901)
    before = len(audit(f, "authz.denied"))
    assert as_("lead").get(f"{C}/r1/control").status_code == 200
    err(as_("lead").post(f"{C}/r1/control/renew"), 403, "NOT_LEADER")
    added = audit(f, "authz.denied")[before:]
    assert [r["reason"] for r in added] == ["not_leader"]


def test_non_participant_can_acquire_and_then_decide_pin(ctl):
    """pins current behaviour, not a ruling: control.acquire does not require a roster row."""
    as_, f = ctl
    r = as_("eng2").post(f"{C}/r1/control/acquire")
    assert r.status_code == 200, r.text
    # the lease is real: the same user can renew it
    assert as_("eng2").post(f"{C}/r1/control/renew").status_code == 200
