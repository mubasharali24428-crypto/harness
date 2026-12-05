"""M3 draft: leader-lease state-transition gaps (design-only, no production edit).

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Uses test_control.py's SQLite fixture with the real
migration 0043 and a frozen clock.
"""

import asyncio

import pytest
from sqlalchemy import text

from harness_orchestrator import collab
from tests.unit.test_control import C, ctl, q, sql  # noqa: F401


def lease_rows(factory):
    return q(factory, "SELECT run_id, holder_user_id, expires_at FROM control_leases ORDER BY run_id")


def run(coro):
    return asyncio.run(coro)


async def expire(factory, run_id):
    async with factory() as db:
        row = await collab.expire_lease_if_due(db, run_id)
        await db.commit()
        return row


def test_expire_lease_if_due_on_leaderless_run_is_a_noop(ctl):
    """Invariant: expiring a run with no lease returns nothing and writes no audit/event."""
    as_, factory = ctl
    assert lease_rows(factory) == []
    before = q(factory, "SELECT action FROM audit_log ORDER BY seq")
    assert run(expire(factory, "r1")) is None
    assert q(factory, "SELECT action FROM audit_log ORDER BY seq") == before
    assert q(factory, "SELECT kind FROM run_collab_events") == []


def test_expire_lease_if_due_demotes_drops_handoff_and_audits_once(ctl):
    """Invariant: one lapsed lease produces exactly one control.expired audit + event."""
    as_, factory = ctl
    assert as_("lead").post(f"{C}/r1/leader").status_code == 200
    assert as_("eng2").post(f"{C}/r1/join").status_code == 200
    hid = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    sql(factory, "UPDATE control_leases SET expires_at = '2000-01-01 00:00:00' WHERE run_id = 'r1'")
    before = len(q(factory, "SELECT seq FROM audit_log"))
    row = run(expire(factory, "r1"))
    assert row is not None and row.holder_user_id == "lead"
    assert lease_rows(factory) == []
    assert q(factory, "SELECT state FROM run_handoffs WHERE id = :i", i=hid)[0].state == "cancelled"
    added = q(factory, "SELECT action FROM audit_log ORDER BY seq")[before:]
    assert [r.action for r in added] == ["control.expired"]
    assert q(factory, "SELECT 1 FROM run_participants WHERE role = 'leader'") == []


@pytest.mark.parametrize("env_value", ["0", "-5"], ids=["zero", "negative"])
def test_lease_ttl_env_zero_or_negative_floors_at_30s(ctl, monkeypatch, env_value):
    """Invariant: lease_ttl() clamps non-positive env values to the 30-second floor."""
    monkeypatch.setenv("HARNESS_CONTROL_LEASE_SECONDS", env_value)
    assert collab.lease_ttl().total_seconds() == 30


def test_lease_ttl_explicit_zero_falls_back_to_env(ctl, monkeypatch):
    """Invariant: an explicit 0 is treated as 'unset' and the env default (900) is used."""
    monkeypatch.delenv("HARNESS_CONTROL_LEASE_SECONDS", raising=False)
    assert collab.lease_ttl(0).total_seconds() == 900


def test_lease_ttl_explicit_value_is_clamped(ctl):
    """Invariant: explicit TTLs are clamped to the 30..3600 second window."""
    assert collab.lease_ttl(1).total_seconds() == 30
    assert collab.lease_ttl(99999).total_seconds() == 3600


def test_sweep_expired_leases_releases_only_due_runs(ctl):
    """Invariant: a sweep releases each due lease once and leaves live leases untouched."""
    as_, factory = ctl
    assert as_("lead").post(f"{C}/r1/leader").status_code == 200
    assert as_("boss").post(f"{C}/r2/leader").status_code == 200
    sql(factory, "UPDATE control_leases SET expires_at = '2000-01-01 00:00:00' WHERE run_id = 'r1'")
    released = run(collab.sweep_expired_leases(factory))
    assert released == 1
    remaining = q(factory, "SELECT run_id, holder_user_id FROM control_leases")
    assert [(r.run_id, r.holder_user_id) for r in remaining] == [("r2", "boss")]
    assert q(factory, "SELECT action FROM audit_log WHERE action = 'control.expired'") != []
