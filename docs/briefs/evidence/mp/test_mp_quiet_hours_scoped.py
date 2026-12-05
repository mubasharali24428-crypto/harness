"""Batch 17 V2 draft: workspace/session quiet-hour rows written straight to the table.

Real notify.emit on the real section1 0046 fixture, real global preference route for the global
row, and direct SQL for scoped rows (the scoped PUT schema refuses timezone/quietHours). db_now is
frozen at 2030-01-01 23:30 UTC. Pins CURRENT behaviour; no ruling on scoped quiet hours.
Printed columns (migration 0046): id, team_id, user_id, scope_kind, scope_id, inapp, email, events,
timezone, quiet_enabled, quiet_start, quiet_end, digest_period, digest_hour, last_digest_at,
version, created_at, updated_at; unique (team_id, user_id, scope_kind, scope_id).
"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from harness_identity import notifications as id_notify
from harness_orchestrator import notify as orch_notify
from tests.test_mp_notify_urgent_mute import (  # noqa: F401
    N, NOW, emit, email_of, env, item, put_prefs, scopes,
)
from tests.test_notifications_support import bearer  # noqa: F401


async def scoped_row(factory, client, who, kind, sid, *, start, end, email="immediate"):
    """Write a scoped preference row with quiet hours through SQL (the PUT schema refuses them)."""
    r = await client.put(f"{N}/preferences/scopes/{kind}/{sid}",
                         json={"email": email}, headers=bearer(who))
    assert r.status_code == 200, r.text
    async with factory() as db:
        await db.execute(text(
            "UPDATE notification_preferences SET timezone='UTC', quiet_enabled=1,"
            " quiet_start=:s, quiet_end=:e WHERE team_id=:t AND user_id=:u"
            " AND scope_kind=:k AND scope_id=:i"),
            {"s": start, "e": end, "t": who["teamId"], "u": who["userId"], "k": kind, "i": sid})
        await db.commit()


async def global_row(client, who, *, enabled, start, end, email="immediate"):
    await put_prefs(client, who, {
        "email": email, "timezone": "UTC",
        "quietHours": {"enabled": enabled, "start": start, "end": end},
    })


async def one(factory, client, who, kind="mention", urgent=False, **scope):
    out = await emit(factory, who, kind=kind, **scope, source_kind="comment" if kind == "mention" else "approval",
                     source_id=f"s-{kind}-{urgent}", urgent=urgent)
    return await email_of(factory, out["id"])


@pytest.mark.parametrize("scope", ["workspace", "session"])
@pytest.mark.parametrize("urgent", [False, True], ids=["nonurgent", "urgent"])
async def test_scoped_quiet_row_alone_is_ignored(env, scope, urgent):
    """notify.py:335-338 reads only the global row; a workspace/session row is inert."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    await global_row(client, eng, enabled=False, start="22:00", end="07:00")
    await scoped_row(factory, client, eng, scope, ids[scope], start="22:00", end="07:00")
    state, reason, due = await one(factory, client, eng, urgent=urgent, **{scope+'_id': ids[scope]})
    # no global quiet window at all -> both urgent and non-urgent are simply "immediate"
    assert (state, reason) == ("pending", "immediate")
    assert str(due).startswith("2030-01-01 23:30")


@pytest.mark.parametrize("global_window,expected_reason,expected_due", [
    (("12:00", "13:00"), "immediate", "2030-01-01 23:30"),   # global outside -> scoped ignored
    (("22:00", "07:00"), "quiet_hours", "2030-01-02 07:00"),  # global inside -> holds
], ids=["global-outside", "global-inside"])
async def test_global_window_wins_over_a_different_scoped_window(
        env, global_window, expected_reason, expected_due):
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    await global_row(client, eng, enabled=True, start=global_window[0], end=global_window[1])
    await scoped_row(factory, client, eng, "workspace", ids["workspace"], start="10:00", end="11:00")
    state, reason, due = await one(factory, client, eng, workspace_id=ids['workspace'])
    assert (state, reason) == ("pending", expected_reason)
    assert str(due).startswith(expected_due)


async def test_urgent_approval_bypasses_even_a_global_window(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await global_row(client, eng, enabled=True, start="22:00", end="07:00")
    state, reason, due = await one(factory, client, eng, kind="approval", urgent=True)
    assert (state, reason) == ("pending", "urgent_bypass")
    assert str(due).startswith("2030-01-01 23:30")


@pytest.mark.parametrize("hour,expected", [
    (0, "2030-01-01 07:00"), (6, "2030-01-01 07:00"),
    (7, None), (12, None), (21, None), (22, "2030-01-02 07:00"),
    (23, "2030-01-02 07:00"),
], ids=["00", "06", "07", "12", "21", "22", "23"])
def test_both_quiet_hour_functions_agree_at_twelve_boundary_points(hour, expected):
    """section4 notify.py:111-129 and section1 notifications.py:136-150 use the same rule."""
    now = datetime(2030, 1, 1, hour, 30, tzinfo=UTC)
    a = orch_notify.quiet_until(now, "UTC", "22:00", "07:00")
    b = id_notify.quiet_until(now, "UTC", "22:00", "07:00")
    assert a == b
    assert (a is None) == (expected is None)
    if a is not None:
        assert str(a).startswith(expected)


def test_twelve_points_include_the_second_day_wrap():
    """the other five points (01-05, 08-11 next day) also agree between the two implementations."""
    for hour in (1, 2, 3, 4, 5, 8, 9, 10, 11):
        now = datetime(2030, 1, 2, hour, 0, tzinfo=UTC) if hour < 8 else datetime(2030, 1, 1, hour, 0, tzinfo=UTC)
        a = orch_notify.quiet_until(now, "UTC", "22:00", "07:00")
        b = id_notify.quiet_until(now, "UTC", "22:00", "07:00")
        assert a == b, (hour, a, b)
