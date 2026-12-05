"""M4 draft: presence / participation / notification edge cases (design-only).

Pure-function tests need no DB. The few HTTP/capacity cases use the part-41 SQLite
fixture from tests.unit.test_presence_support. Run from the snapshot's
section4/tests/unit/ with PYTHONPATH pointing at the snapshot.
"""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from harness_contracts.roles import Role

from harness_orchestrator import notify, participation, presence
from tests.unit import test_presence_support as support
from tests.unit.test_presence_support import env as env  # noqa: F401

P = "/api/v1/orchestrator"
T0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)


def row(state, last_seen, expires_at):
    return SimpleNamespace(state=state, last_seen=last_seen, expires_at=expires_at)


def seat_many(env_, monkeypatch, n):
    for i in range(n):
        name = f"u{i}"
        monkeypatch.setitem(support.USERS, name, ("team-a", Role.ENGINEER))
        env_.seat("r1", name)


# ---------------------------------------------------------------- participation capacity


def test_capacity_ok_exact_limit_and_existing_member(env, monkeypatch):
    """Invariant: exactly-at-limit refuses a newcomer but never an existing member."""
    env.seat("r1", "lead", "leader")
    seat_many(env, monkeypatch, 19)
    # 20 seats incl. leader: one more new user is over the cap, an existing one is fine.
    assert env.run(lambda db: participation.capacity_ok(db, "r1", "team-a", "new")) is False
    assert env.run(lambda db: participation.capacity_ok(db, "r1", "team-a", "u0")) is True


def test_capacity_limit_lowered_below_current_count(env, monkeypatch):
    """Invariant: lowering the cap does not evict existing members but refuses newcomers."""
    env.seat("r1", "lead", "leader")
    seat_many(env, monkeypatch, 3)
    from sqlalchemy import text

    async def lower(db):
        await db.execute(
            text("INSERT INTO team_presence_settings"
                 " (team_id, mode, stale_seconds, max_participants, updated_at)"
                 " VALUES ('team-a', 'full', 90, 2, :now)"), {"now": T0}
        )
        await db.commit()

    env.run(lower)
    assert env.run(lambda db: participation.capacity_ok(db, "r1", "team-a", "u0")) is True
    assert env.run(lambda db: participation.capacity_ok(db, "r1", "team-a", "new")) is False


def test_two_users_take_the_last_two_seats_in_sequence(env, monkeypatch):
    """Invariant: the 20th seat is admitted and the 21st gets one stable SESSION_FULL refusal."""
    env.seat("r1", "lead", "leader")
    seat_many(env, monkeypatch, 17)
    r1 = env.as_("eng2").post(f"{P}/runs/r1/participation/rejoin")
    r2 = env.as_("eng3").post(f"{P}/runs/r1/participation/rejoin")
    assert r1.status_code == 200 and r2.status_code == 200
    r3 = env.as_("eng4").post(f"{P}/runs/r1/participation/rejoin")
    assert r3.status_code == 409 and r3.json()["detail"]["error"]["code"] == "SESSION_FULL"
    assert env.audit().count("participant.capacity_refused") == 1


def test_same_user_rejoin_is_idempotent_and_does_not_consume_a_seat(env):
    """Invariant: a member re-joining again is a no-op, never a capacity refusal."""
    env.seat("r1", "lead", "leader")
    env.seat("r1", "eng2")
    first = env.as_("eng2").post(f"{P}/runs/r1/participation/rejoin").json()
    second = env.as_("eng2").post(f"{P}/runs/r1/participation/rejoin").json()
    assert first["changed"] is False and second["changed"] is False
    assert env.audit().count("participant.rejoined") == 0


# ---------------------------------------------------------------- presence.bucket / merge_status


@pytest.mark.parametrize(
    "seconds,expected",
    [
        (299, "under_5_min"), (300, "under_1_hour"),
        (3599, "under_1_hour"), (3600, "under_1_day"),
        (86399, "under_1_day"), (86400, None),
    ],
    ids=["299", "300", "3599", "3600", "86399", "86400"],
)
def test_bucket_boundaries_are_half_open(seconds, expected):
    """Invariant: each bucket edge belongs to the older bucket, retention ends at 24 h."""
    assert presence.bucket(timedelta(seconds=seconds)) == expected


def test_merge_status_one_second_either_side_of_expiry():
    """Invariant: a device is idle until its expiry instant, then disconnected with a bucket."""
    at = T0
    rows = [row("idle", at - timedelta(seconds=10), at + timedelta(seconds=1))]
    assert presence.merge_status(rows, "full", at) == {"status": "idle"}
    rows = [row("online", at - timedelta(seconds=10), at - timedelta(seconds=1))]
    assert presence.merge_status(rows, "full", at)["status"] == "disconnected"


def test_merge_status_clock_skew_future_heartbeat_is_live():
    """Invariant: a heartbeat timestamp in the future counts as live, never as a stale row."""
    at = T0
    rows = [row("idle", at + timedelta(seconds=30), at + timedelta(seconds=90))]
    assert presence.merge_status(rows, "full", at) == {"status": "idle"}


def test_merge_status_many_tabs_online_beats_idle_and_disconnected():
    """Invariant: with many device rows one live online tab wins over idle/expired tabs."""
    at = T0
    rows = [
        row("idle", at - timedelta(seconds=10), at + timedelta(seconds=50)) for _ in range(10)
    ] + [row("online", at - timedelta(seconds=1), at + timedelta(seconds=50)),
         row("idle", at - timedelta(days=2), at - timedelta(days=2))]
    assert presence.merge_status(rows, "full", at) == {"status": "online"}
    assert presence.merge_status(rows, "limited", at) == {"status": "online"}


def test_leave_then_a_late_heartbeat_restores_presence(env):
    """Invariant: presence/leave expires now; a later heartbeat from the same tab is live again."""
    env.seat("r1", "eng2")
    assert env.beat("eng2").status_code == 200
    assert env.as_("eng2").post(f"{P}/runs/r1/presence/leave", json={"deviceId": "d1"}).json()["expiredDevices"] == 1
    env.tick(seconds=1)
    assert env.beat("eng2").status_code == 200
    assert env.presence("eng2")["eng2"]["presence"]["status"] == "online"


# ---------------------------------------------------------------- notify.quiet_until / resolve


def test_quiet_until_crosses_midnight():
    """Invariant: a 22:00-07:00 window returns the next 07:00 UTC instant."""
    now = datetime(2026, 1, 1, 23, 30, tzinfo=UTC)
    out = notify.quiet_until(now, "UTC", "22:00", "07:00")
    assert out == datetime(2026, 1, 2, 7, 0, tzinfo=UTC)


def test_quiet_until_dst_fall_back_new_york():
    """Invariant: on the repeated hour the window ends at the post-transition local 02:00."""
    now = datetime(2026, 11, 1, 5, 30, tzinfo=UTC)  # 01:30 EDT
    out = notify.quiet_until(now, "America/New_York", "01:00", "02:00")
    expected = datetime(2026, 11, 1, 2, 0, tzinfo=ZoneInfo("America/New_York")).astimezone(UTC)
    assert out == expected


def test_quiet_until_dst_spring_forward_london():
    """Invariant: on the skipped hour a window starting inside it still returns a UTC instant."""
    now = datetime(2026, 3, 29, 0, 45, tzinfo=UTC)  # 00:45 GMT, before the 01:00 skip
    out = notify.quiet_until(now, "Europe/London", "00:30", "01:30")
    assert out is not None and out >= now


@pytest.mark.parametrize("zone", ["Not/AZone", None], ids=["invalid", "none"])
def test_quiet_until_unknown_or_none_zone_falls_back_to_utc(zone):
    """Invariant: an unknown/absent zone is treated as UTC, never as an exception."""
    now = datetime(2026, 1, 1, 1, 0, tzinfo=UTC)
    assert notify.quiet_until(now, zone, "22:00", "07:00") == datetime(
        2026, 1, 1, 7, 0, tzinfo=UTC
    )


def test_quiet_until_equal_start_and_end_is_no_window():
    """Invariant: start == end means no quiet hours, whatever the zone."""
    assert notify.quiet_until(T0, "UTC", "09:00", "09:00") is None


def test_resolve_precedence_run_over_session_over_team():
    """Invariant: more specific scopes win; inside one scope the event entry wins."""
    rows = [
        {"scope_kind": "team", "inapp": "on", "email": "on", "events": {}},
        {"scope_kind": "session", "inapp": "off", "email": "digest",
         "events": {"approval": {"inapp": "on"}}},
        {"scope_kind": "run", "inapp": "off", "email": "off",
         "events": {"approval": {"email": "urgent"}}},
    ]
    # A more specific scope wins even when it turns a channel OFF.
    assert notify.resolve(rows, "approval") == ("off", "urgent")
    assert notify.resolve(rows, "mention") == ("off", "off")
