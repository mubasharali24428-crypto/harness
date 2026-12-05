"""Batch 11 P5 draft: flood behaviour and caps on multiplayer routes.

Run from the snapshot's section4/tests/unit/ with PYTHONPATH pointing at the snapshot.
A test that ends in _pin pins current behaviour, not a ruling. The per-IP limiter is
installed only in the deploy assembly; these SQLite fixtures exercise the route-level
and structural caps, and the limiter registry itself is pinned separately.
"""

import pytest

from harness_orchestrator import delivery
from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, env as cenv, lead_run,
)
from tests.unit.test_discussion_support import (  # noqa: F401
    P as DP, base as dbase, env as denv,
)
from tests.unit.test_presence_support import (  # noqa: F401
    P as PP, env as penv,
)


def code(r):
    return r.json()["detail"]["error"]["code"]


def test_limiter_registry_pin():
    """pins current behaviour, not a ruling: only nine collab mutation templates are protected."""
    templates = set(delivery.MUTATION_ROUTE_LIMITS)
    assert len(templates) == 9
    assert all("/runs/{runId}/" in t for t in templates)
    assert not any(x in t for t in templates for x in (
        "/participation", "/presence", "/comments", "/notifications", "/approvals\""))
    # the list path shares the POST /approvals path with the 3 s poll and is deliberately absent
    assert f"/api/v1/orchestrator/runs/{{runId}}/approvals" not in templates


def test_approval_request_flood_has_no_route_cap_pin(cenv):
    """pins current behaviour, not a ruling: 30 rapid approval requests are all accepted."""
    as_, f = cenv
    lead_run(as_)
    statuses = [as_("eng2").post(f"{P}/r1/approvals", json=PROPOSAL).status_code for _ in range(30)]
    assert statuses == [201] * 30
    assert len(as_("view").get(f"{P}/r1/approvals").json()["approvals"]) == 30


def test_handoff_flood_is_bounded_by_one_pending_pin(cenv):
    """pins current behaviour, not a ruling: a second handoff is refused until the first resolves."""
    as_, f = cenv
    lead_run(as_)
    statuses = [as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "eng2"}).status_code
                for _ in range(20)]
    assert statuses[0] == 200 and statuses[1:] == [409] * 19
    assert f is not None


def test_comment_flood_has_no_route_cap_pin(denv):
    """pins current behaviour, not a ruling: 20 rapid comments are all written."""
    statuses = [denv.as_("lead").post(dbase("run", "r1"), json={"body": f"msg {i}"}).status_code
                for i in range(20)]
    assert statuses == [201] * 20
    assert len(denv.listing("lead", "run", "r1")["comments"]) == 20


@pytest.mark.parametrize("count", [10, 11], ids=["at_cap", "over_cap"])
def test_mentions_are_capped_at_ten_pin(denv, count):
    """pins current behaviour, not a ruling: an 11th mention is a 422 validation refusal."""
    body = {"body": "ping", "mentions": [f"eng{i}" for i in range(count)]}
    r = denv.as_("lead").post(dbase("run", "r1"), json=body)
    assert r.status_code == (201 if count == 10 else 422)


def test_eleventh_device_is_rate_limited_pin(penv):
    """pins current behaviour, not a ruling: the 11th active device gets 429 TOO_MANY_DEVICES."""
    penv.seat("r1", "eng2")
    for i in range(10):
        assert penv.as_("eng2").post(
            f"{PP}/runs/r1/presence/heartbeat", json={"deviceId": f"d{i}", "state": "online"}
        ).status_code == 200
    too_many = penv.as_("eng2").post(
        f"{PP}/runs/r1/presence/heartbeat", json={"deviceId": "d10", "state": "online"}
    )
    assert too_many.status_code == 429 and code(too_many) == "TOO_MANY_DEVICES"


def test_twenty_first_participant_is_refused_pin(penv, monkeypatch):
    """pins current behaviour, not a ruling: the roster cap is 20 and the 21st is refused."""
    from harness_contracts.roles import Role
    from tests.unit import test_presence_support as support

    penv.seat("r1", "lead", "leader")
    for i in range(19):
        name = f"u{i}"
        monkeypatch.setitem(support.USERS, name, ("team-a", Role.ENGINEER))
        penv.seat("r1", name)
    r = penv.as_("eng2").post(f"{PP}/runs/r1/participation/rejoin")
    assert r.status_code == 409 and code(r) == "SESSION_FULL"
