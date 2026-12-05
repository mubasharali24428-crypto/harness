"""Batch 18 W4 draft: run the REAL section1 email jobs on held / digest rows.

Base: the reviewer-fixed test_mp_quiet_hours_scoped.py (scope ids passed to emit) and the
test_mp_notify_urgent_mute.py fixtures. deliver_due and run_digests are the real functions;
the only double is the delivery sink (an in-memory object with an async deliver()). All prefs are
set through real routes except the scoped quiet rows, written by SQL as in V2. Pins CURRENT
behaviour; no ruling on scoped quiet hours. Copy to snapshot section1/tests.
"""

import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from harness_identity import notifications as id_notify
from harness_orchestrator import notify as orch_notify
from tests.test_mp_notify_urgent_mute import (  # noqa: F401
    N, NOW, emit, email_of, env, item, put_prefs, scopes,
)
from tests.test_mp_quiet_hours_scoped import global_row, scoped_row  # noqa: F401
from tests.test_notifications_support import bearer  # noqa: F401


class Sink:
    def __init__(self, ok=True):
        self.ok, self.calls = ok, []

    async def deliver(self, to, subject, html_body, plain):
        self.calls.append((to, subject))
        return self.ok, (None if self.ok else "boom")


def email(r):
    return json.loads(r["delivery"])["email"]


async def rows(factory, who):
    async with factory() as db:
        rs = (await db.execute(text("SELECT * FROM notification_inbox WHERE user_id=:u ORDER BY created_at,id"),
                               {"u": who["userId"]})).mappings().all()
    return [dict(r) for r in rs]


async def test_signatures_and_quiet_until_call_sites():
    import inspect
    assert str(inspect.signature(id_notify.deliver_due)) == (
        "(factory, now: datetime.datetime, *, delivery=None, settings=None, limit: int = 100) -> dict[str, int]")
    assert str(inspect.signature(id_notify.run_digests)) == (
        "(factory, now: datetime.datetime, *, delivery=None, settings=None) -> dict[str, int]")
    src = (id_notify.__file__ and open(id_notify.__file__).read().splitlines())
    assert 'until = quiet_until(now, glob["timezone"], glob["quiet_start"], glob["quiet_end"])' in src[992]
    assert 'if gp.get("quiet_enabled") and quiet_until(' in src[1061]


async def test_due_gate_and_send_at_0700(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await global_row(client, eng, enabled=True, start="22:00", end="07:00")
    out = await emit(factory, eng, kind="approval")
    nid = out["id"]
    state, reason, due = await email_of(factory, nid)
    assert (state, reason) == ("pending", "quiet_hours")
    assert str(due).startswith("2030-01-02 07:00")
    sink = Sink()
    before = NOW + timedelta(minutes=1)  # 23:31, still inside the window but before the row's due
    got = await id_notify.deliver_due(factory, before, delivery=sink)
    assert got == {"scanned": 0, "sent": 0, "failed": 0, "retried": 0, "skipped": 0, "held": 0}
    assert sink.calls == [] and (await email_of(factory, nid))[0] == "pending"
    got = await id_notify.deliver_due(factory, datetime(2030, 1, 2, 7, 0, tzinfo=UTC), delivery=sink)
    assert got["scanned"] == 1 and got["sent"] == 1
    r = await item(factory, nid)
    assert r["email_state"] == "sent" and email(r)["reason"] == "delivered" and email(r)["attempts"] == 1
    assert r["state"] == "unread"  # the in-app channel is untouched
    assert len(sink.calls) == 1


async def test_job_rechecks_the_global_window_at_send_time(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"email": "immediate"})
    out = await emit(factory, eng, kind="approval")
    nid = out["id"]
    assert (await email_of(factory, nid))[1] == "immediate"
    await global_row(client, eng, enabled=True, start="22:00", end="07:00")  # switched on AFTER emit
    sink = Sink()
    got = await id_notify.deliver_due(factory, NOW + timedelta(minutes=1), delivery=sink)
    assert got["scanned"] == 1 and got["sent"] == 0 and got["held"] == 1
    r = await item(factory, nid)
    assert r["email_state"] == "pending" and email(r)["reason"] == "quiet_hours"
    assert str(r["email_due_at"]).startswith("2030-01-02 07:00") and sink.calls == []


async def test_job_uses_only_the_global_row_for_quiet(env):
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    await global_row(client, eng, enabled=False, start="12:00", end="13:00")
    await scoped_row(factory, client, eng, "workspace", ids["workspace"], start="22:00", end="07:00")
    await scoped_row(factory, client, eng, "session", ids["session"], start="22:00", end="07:00")
    out = await emit(factory, eng, kind="approval", workspace_id=ids["workspace"],
                     session_id=ids["session"])
    nid = out["id"]
    assert (await email_of(factory, nid))[1] == "immediate"
    sink = Sink()
    got = await id_notify.deliver_due(factory, NOW + timedelta(minutes=1), delivery=sink)
    assert got["sent"] == 1 and got["held"] == 0 and len(sink.calls) == 1
    assert (await item(factory, nid))["email_state"] == "sent"


async def test_urgent_row_is_sent_inside_a_global_window(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await global_row(client, eng, enabled=True, start="22:00", end="07:00")
    out = await emit(factory, eng, kind="approval", urgent=True)
    nid = out["id"]
    assert (await email_of(factory, nid))[1] == "urgent_bypass"
    sink = Sink()
    got = await id_notify.deliver_due(factory, NOW + timedelta(minutes=1), delivery=sink)
    assert got["sent"] == 1 and got["held"] == 0 and len(sink.calls) == 1


async def test_digests_skip_only_for_a_global_window_then_send(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await global_row(client, eng, enabled=True, start="22:00", end="07:00", email="digest")
    out = await emit(factory, eng, kind="approval")
    nid = out["id"]
    assert (await email_of(factory, nid))[0] == "digest"
    sink = Sink()
    got = await id_notify.run_digests(factory, NOW + timedelta(minutes=1), delivery=sink)
    assert got == {"users": 0, "sent": 0, "failed": 0, "retried": 0, "skipped": 0}
    assert sink.calls == [] and (await email_of(factory, nid))[0] == "digest"
    got = await id_notify.run_digests(factory, datetime(2030, 1, 2, 8, 1, tzinfo=UTC), delivery=sink)
    assert got["users"] == 1 and got["sent"] == 1 and len(sink.calls) == 1
    r = await item(factory, nid)
    assert r["email_state"] == "sent" and email(r)["reason"] == "digest_delivered"
    async with factory() as db:
        last = (await db.execute(text("SELECT last_digest_at FROM notification_preferences"
                                      " WHERE team_id=:t AND user_id=:u AND scope_kind='global'"),
                                 {"t": eng["teamId"], "u": eng["userId"]})).scalar()
    assert last is not None


async def test_digests_ignore_a_different_scoped_quiet_row(env):
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    await global_row(client, eng, enabled=False, start="12:00", end="13:00", email="digest")
    await scoped_row(factory, client, eng, "workspace", ids["workspace"], start="22:00", end="07:00",
                     email="digest")
    out = await emit(factory, eng, kind="approval", workspace_id=ids["workspace"])
    assert (await email_of(factory, out["id"]))[0] == "digest"
    sink = Sink()
    got = await id_notify.run_digests(factory, NOW + timedelta(minutes=1), delivery=sink)
    assert got["sent"] == 1 and len(sink.calls) == 1
