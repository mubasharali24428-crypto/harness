"""Batch 15 T5 draft: control takeover grace and presence boundaries.

Snapshot e92fd5a6. Uses test_control.py's ctl fixture (real migration 0043, frozen clock,
presence tables). Pins current behaviour; no ruling.
"""

import pytest

from tests.unit.test_control import (  # noqa: F401
    C, audit, ctl, hold, join, q,
)


def code(r):
    return r.json()["detail"]["error"]["code"]


def beat(as_, user="lead", state="online", expires="+00:10:00"):
    return as_(user).post(f"{C}/r1/presence/heartbeat",
                          json={"deviceId": "d1", "state": state})


@pytest.mark.parametrize("seconds,expected", [(59, 409), (60, 200), (61, 200)],
                         ids=["59s", "60s", "61s"])
def test_grace_boundary_without_presence(ctl, seconds, expected):
    """takeover starts exactly at 60 seconds since the holder's renewal with no presence."""
    as_, f = ctl
    hold(as_)
    join(as_, "eng2")
    as_.clock.advance(seconds)
    r = as_("eng2").post(f"{C}/r1/control/acquire")
    assert r.status_code == expected, r.text
    if expected == 200:
        assert r.json()["takeover"] is True


@pytest.mark.parametrize("state,expires,expected", [
    ("online", "+00:10:00", 409),   # live presence
    ("idle", "+00:10:00", 409),
    ("online", "-00:00:01", 200),   # expired presence
], ids=["online", "idle", "expired"])
def test_presence_rows_at_the_boundary(ctl, state, expires, expected):
    """a live presence row blocks takeover; an expired one does not."""
    as_, f = ctl
    from datetime import timedelta
    from sqlalchemy import text
    import asyncio
    hold(as_)
    join(as_, "eng2")
    delta = timedelta(seconds=600) if expires.startswith("+") else timedelta(seconds=-1)

    async def seed():
        async with f() as db:
            await db.execute(text(
                "INSERT INTO presence_records (scope_kind,scope_id,team_id,user_id,device_id,"
                "state,last_seen,expires_at) VALUES ('run','r1','team-a','lead','d1',:s,:n,:e)"),
                {"s": state, "n": as_.clock.t, "e": as_.clock.t + delta})
            await db.commit()

    asyncio.run(seed())
    as_.clock.advance(61)
    r = as_("eng2").post(f"{C}/r1/control/acquire")
    assert r.status_code == expected, r.text


@pytest.mark.parametrize("mode,expected", [("off", 409), ("limited", 200), ("full", 200)],
                         ids=["off", "limited", "full"])
def test_presence_mode_at_the_boundary(ctl, mode, expected):
    """mode off/limited with no presence: off returns None from _connected and is not takeable."""
    as_, f = ctl
    from sqlalchemy import text
    import asyncio
    hold(as_)
    join(as_, "eng2")

    async def set_mode():
        async with f() as db:
            await db.execute(text(
                "INSERT INTO team_presence_settings (team_id,mode,stale_seconds,max_participants)"
                " VALUES ('team-a',:m,90,20)"), {"m": mode})
            await db.commit()

    asyncio.run(set_mode())
    as_.clock.advance(61)
    taken = as_("eng2").post(f"{C}/r1/control/acquire")
    assert taken.status_code == expected, taken.text


def test_takeover_audit_detail(ctl):
    """a takeover audit row carries takeover=holder_disconnected."""
    as_, f = ctl
    hold(as_)
    join(as_, "eng2")
    as_.clock.advance(61)
    assert as_("eng2").post(f"{C}/r1/control/acquire").status_code == 200
    rows = [r for r in audit(f, "control.acquired") if r.get("takeover")]
    assert rows and rows[-1]["takeover"] == "holder_disconnected"


def test_viewer_cannot_take_over(ctl):
    """a viewer is refused at the role gate."""
    as_, f = ctl
    hold(as_)
    as_.clock.advance(61)
    r = as_("view").post(f"{C}/r1/control/acquire")
    assert r.status_code == 403 and code(r) == "ROLE_DENIED"


def test_non_participant_engineer_auto_joins_and_takes_over(ctl):
    """acquire calls collab.join first, so a non-participant can take over."""
    as_, f = ctl
    hold(as_)
    as_.clock.advance(61)
    r = as_("eng3").post(f"{C}/r1/control/acquire")
    assert r.status_code == 200, r.text
    assert q(f, "SELECT 1 FROM run_participants WHERE user_id='eng3'") != []
