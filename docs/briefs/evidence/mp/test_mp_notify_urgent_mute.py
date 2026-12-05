"""Gap-closing draft G1 (batch 15 T3 holes): urgent vs mute, in-app preference off, email modes, quiet hours, grouping.

Copy to the snapshot's section1/tests/ and run with the section1 venv and section4/src on PYTHONPATH
(the emitter is section4's notify.emit; the tables, routes and fixtures are section1's). Uses the REAL
`notify.emit`, the REAL preference and mute routes, and the REAL session/workspace/run rows. The clock
(`notify.db_now`) is the only double. Pins CURRENT behaviour; no ruling.
"""

import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import text

from harness_orchestrator import notify as orch_notify
from tests.test_sessions_support import add_member
from tests.test_notifications_support import (  # noqa: F401
    N, bearer, create_session, create_ws, make_env, put_prefs, seed_project, seed_run, seed_team,
)

NOW = datetime(2030, 1, 1, 23, 30, tzinfo=UTC)  # inside 22:00-07:00 UTC


@pytest.fixture
async def env(monkeypatch):
    monkeypatch.setattr(orch_notify, "db_now", lambda: NOW)
    async with make_env(monkeypatch) as (client, factory, clock):
        team = await seed_team(factory, ("admin@a.io", "admin"), ("eng@a.io", "engineer"))
        yield client, factory, team


async def emit(factory, who, **kw):
    kw.setdefault("source_kind", kw.get("kind", "approval"))
    kw.setdefault("source_id", "s1")
    async with factory() as db:
        out = await orch_notify.emit(db, team_id=who["teamId"], user_id=who["userId"], **kw)
        await db.commit()
        return out


async def item(factory, nid):
    async with factory() as db:
        r = (await db.execute(text("SELECT * FROM notification_inbox WHERE id=:i"), {"i": nid})).mappings().first()
        return dict(r)


async def count_rows(factory, who):
    async with factory() as db:
        return (await db.execute(text("SELECT count(*) FROM notification_inbox WHERE user_id=:u"),
                                 {"u": who["userId"]})).scalar()


async def mute(client, who, kind, sid):
    r = await client.post(f"{N}/mute", json={"scopeKind": kind, "scopeId": sid}, headers=bearer(who))
    assert r.status_code == 201, r.text


async def scopes(client, factory, admin, eng):
    """A real workspace, session and run (with its project) in the admin's team."""
    ws = await create_ws(client, admin)
    sess = await create_session(client, admin)
    await add_member(client, admin, sess["id"], eng)
    project = await seed_project(factory, admin["teamId"])
    run = await seed_run(factory, project)
    return {"workspace": ws["id"], "session": sess["id"], "run": run}


# ---------------------------------------------------------------- urgent versus mute

@pytest.mark.parametrize("scope_kind", ["kind", "run", "session", "workspace"])
async def test_a_mute_silences_non_urgent_but_not_urgent(env, scope_kind):
    """notify.py:290-292: mute is checked only when `not urgent`. Four mute scopes, same rule."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    sid = "approval" if scope_kind == "kind" else ids[scope_kind]
    await mute(client, eng, scope_kind, sid)
    ctx = {"run_id": ids["run"]} if scope_kind == "run" else (
        {"session_id": ids["session"]} if scope_kind == "session" else (
            {"workspace_id": ids["workspace"]} if scope_kind == "workspace" else {"run_id": ids["run"]}))
    quiet = await emit(factory, eng, kind="approval", source_id="n1", **ctx)
    loud = await emit(factory, eng, kind="approval", source_id="u1", urgent=True, **ctx)
    assert quiet == {"status": "suppressed", "reason": "muted"}
    assert loud["status"] == "created"
    assert (await item(factory, loud["id"]))["urgent"] in (1, True)
    assert await count_rows(factory, eng) == 1


async def test_a_mute_scoped_elsewhere_does_not_silence(env):
    """A mute of one run does not touch another run's event."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    other_run = await seed_run(factory, await seed_project(factory, admin["teamId"], "p2"))
    await mute(client, eng, "run", ids["run"])
    out = await emit(factory, eng, kind="approval", run_id=other_run)
    assert out["status"] == "created"


# ---------------------------------------------------------------- in-app preference

async def test_global_inapp_off_suppresses_even_urgent(env):
    """notify.py:287-289: the in-app `off` check comes BEFORE the urgent exemption, so urgent is suppressed too."""
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"inapp": "off"})
    for urgent in (False, True):
        out = await emit(factory, eng, kind="approval", source_id=f"x{urgent}", urgent=urgent)
        assert out == {"status": "suppressed", "reason": "inapp_off"}
    assert await count_rows(factory, eng) == 0


async def test_per_event_inapp_off_only_hits_that_kind(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"events": {"approval": {"inapp": "off"}}})
    assert (await emit(factory, eng, kind="approval"))["reason"] == "inapp_off"
    assert (await emit(factory, eng, kind="mention", source_kind="comment", source_id="c1"))["status"] == "created"


async def test_a_session_scope_can_turn_in_app_back_on_over_a_global_off(env):
    """resolve(): more specific scope wins (notify.py:81-92): session `on` beats global `off`."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    await put_prefs(client, eng, {"inapp": "off"})
    await put_prefs(client, eng, {"inapp": "on"}, path=f"/preferences/scopes/session/{ids['session']}")
    on = await emit(factory, eng, kind="approval", session_id=ids["session"], source_id="in-session")
    off = await emit(factory, eng, kind="approval", source_id="no-session")
    assert on["status"] == "created" and off == {"status": "suppressed", "reason": "inapp_off"}


# ---------------------------------------------------------------- email modes and quiet hours

async def email_of(factory, nid):
    r = await item(factory, nid)
    return r["email_state"], json.loads(r["delivery"])["email"]["reason"], r["email_due_at"]


@pytest.mark.parametrize("mode,urgent,state,reason", [
    ("off", False, "none", "not_opted_in"),
    ("off", True, "none", "not_opted_in"),
    ("urgent", False, "none", "urgent_only"),
    ("urgent", True, "pending", "immediate"),
    ("immediate", False, "pending", "immediate"),
    ("digest", False, "digest", "digest"),
    ("digest", True, "pending", "immediate"),
], ids=["off", "off-urgent", "urgent-mode", "urgent-mode-urgent", "immediate", "digest", "digest-urgent"])
async def test_email_mode_matrix(env, mode, urgent, state, reason):
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"email": mode})
    out = await emit(factory, eng, kind="approval", urgent=urgent)
    got_state, got_reason, due = await email_of(factory, out["id"])
    assert (got_state, got_reason) == (state, reason)
    assert (due is None) == (state in ("none", "digest"))


async def test_quiet_hours_hold_non_urgent_mail_until_they_end_but_urgent_bypasses(env):
    """22:00-07:00 UTC and `now` 23:30: non-urgent due 07:00 next day (quiet_hours), urgent due now (urgent_bypass)."""
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"email": "immediate", "timezone": "UTC",
                                  "quietHours": {"enabled": True, "start": "22:00", "end": "07:00"}})
    held = await emit(factory, eng, kind="mention", source_kind="comment", source_id="c1")
    urgent = await emit(factory, eng, kind="approval", urgent=True)
    s1, r1, d1 = await email_of(factory, held["id"])
    s2, r2, d2 = await email_of(factory, urgent["id"])
    assert (s1, r1) == ("pending", "quiet_hours") and str(d1).startswith("2030-01-02 07:00")
    assert (s2, r2) == ("pending", "urgent_bypass") and str(d2).startswith("2030-01-01 23:30")


async def test_quiet_hours_do_not_touch_in_app_delivery(env):
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"email": "immediate", "timezone": "UTC",
                                  "quietHours": {"enabled": True, "start": "22:00", "end": "07:00"}})
    out = await emit(factory, eng, kind="mention", source_kind="comment", source_id="c1")
    assert json.loads((await item(factory, out["id"]))["delivery"])["inapp"] == "delivered"


# ---------------------------------------------------------------- grouping

async def test_three_unkeyed_approvals_in_one_window_group_into_one_row(env):
    """No dedupe key: same group key inside the 600 s window -> status `grouped`, count grows; urgent is a separate group."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    outs = [await emit(factory, eng, kind="approval", run_id=ids["run"], source_id=f"a{i}") for i in range(3)]
    assert [o["status"] for o in outs] == ["created", "grouped", "grouped"]
    assert (await item(factory, outs[0]["id"]))["count"] == 3
    u = await emit(factory, eng, kind="approval", run_id=ids["run"], source_id="u", urgent=True)
    assert u["status"] == "created" and u["id"] != outs[0]["id"]
    assert await count_rows(factory, eng) == 2


async def test_a_read_group_row_is_not_reused(env):
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    first = await emit(factory, eng, kind="approval", run_id=ids["run"], source_id="a0")
    r = await client.post(f"{N}/{first['id']}/read", headers=bearer(eng))
    assert r.status_code == 200
    second = await emit(factory, eng, kind="approval", run_id=ids["run"], source_id="a1")
    assert second["status"] == "created" and second["id"] != first["id"]


# ------------------------------------------------- scope precedence and quiet-hour source

@pytest.mark.parametrize("global_mode,ws_mode,session_mode,expected", [
    ("off", "on", None, "created"),       # workspace overrides global
    ("off", "on", "off", "inapp_off"),    # session overrides workspace (and global)
    ("on", "off", "on", "created"),       # session overrides workspace
    ("on", "off", None, "inapp_off"),     # workspace overrides global
], ids=["ws-over-global", "session-over-ws", "session-over-ws-on", "ws-off"])
async def test_inapp_scope_precedence(env, global_mode, ws_mode, session_mode, expected):
    """notify.py:280-288: rows are sorted global -> workspace -> session; the last value wins."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    await put_prefs(client, eng, {"inapp": global_mode})
    await put_prefs(client, eng, {"inapp": ws_mode},
                    path=f"/preferences/scopes/workspace/{ids['workspace']}")
    if session_mode:
        await put_prefs(client, eng, {"inapp": session_mode},
                        path=f"/preferences/scopes/session/{ids['session']}")
    out = await emit(factory, eng, kind="approval", run_id=ids["run"], source_id="precedence",
                     session_id=ids["session"], workspace_id=ids["workspace"])
    assert out.get("reason", out["status"]) == expected


@pytest.mark.parametrize("mode,state,reason", [
    ("off", "none", "not_opted_in"),
    ("urgent", "none", "urgent_only"),
    ("immediate", "pending", "immediate"),
    ("digest", "digest", "digest"),
], ids=["off", "urgent", "immediate", "digest"])
async def test_mention_email_modes(env, mode, state, reason):
    """Non-urgent mention with each email mode (notify.py:329-345)."""
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"email": mode})
    out = await emit(factory, eng, kind="mention", source_kind="comment", source_id="m")
    got_state, got_reason, due = await email_of(factory, out["id"])
    assert (got_state, got_reason) == (state, reason)
    assert (due is None) == (state in ("none", "digest"))


async def test_quiet_hours_come_only_from_the_global_preference_row(env):
    """The scoped PUT schema (notifications.py:683-699) accepts inapp/email/events only, so quiet hours
    can only be written on the global row; notify.py:335-338 reads only that row."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    r = await client.put(f"{N}/preferences/scopes/workspace/{ids['workspace']}",
                         json={"email": "immediate", "timezone": "UTC",
                               "quietHours": {"enabled": True, "start": "12:00", "end": "13:00"}},
                         headers=bearer(eng))
    assert r.status_code == 422 and "timezone" in r.text  # scoped schema forbids it
    await put_prefs(client, eng, {"email": "immediate", "timezone": "UTC",
                                  "quietHours": {"enabled": True, "start": "22:00", "end": "07:00"}})
    _, reason, due = await email_of(factory, (
        await emit(factory, eng, kind="mention", source_kind="comment", source_id="q"))["id"])
    assert reason == "quiet_hours" and str(due).startswith("2030-01-02 07:00")
    await put_prefs(client, eng, {"email": "immediate", "timezone": "UTC",
                                  "quietHours": {"enabled": False, "start": "22:00", "end": "07:00"}})
    _, reason2, due2 = await email_of(factory, (
        await emit(factory, eng, kind="mention", source_kind="comment", source_id="q2"))["id"])
    assert reason2 == "immediate" and str(due2).startswith("2030-01-01 23:30")


@pytest.mark.parametrize("start,end,reason,due_prefix", [
    ("22:00", "07:00", "immediate", "2030-01-01 23:30"),  # 08:30 JST is outside
    ("07:00", "09:00", "quiet_hours", "2030-01-02 00:00"),  # 08:30 JST is inside
], ids=["outside", "inside"])
async def test_quiet_hours_are_in_the_users_timezone(env, start, end, reason, due_prefix):
    """notify.py:111-129: wall-clock window is interpreted in the global row's timezone."""
    client, factory, team = env
    eng = team["eng@a.io"]
    await put_prefs(client, eng, {"email": "immediate", "timezone": "Asia/Tokyo",
                                  "quietHours": {"enabled": True, "start": start, "end": end}})
    got_reason, due = (await email_of(factory, (
        await emit(factory, eng, kind="mention", source_kind="comment", source_id="tz"))["id"]))[1:]
    assert got_reason == reason and str(due).startswith(due_prefix)


async def test_three_grouped_approvals_share_one_group_key_and_urgent_does_not(env):
    """notify.py:294-302: group_key carries run and the urgent marker; count grows on unread rows."""
    client, factory, team = env
    eng, admin = team["eng@a.io"], team["admin@a.io"]
    ids = await scopes(client, factory, admin, eng)
    outs = [await emit(factory, eng, kind="approval", run_id=ids["run"], source_id=f"g{i}")
            for i in range(3)]
    rows = [await item(factory, o["id"]) for o in outs]
    assert len({r["group_key"] for r in rows}) == 1
    assert [r["count"] for r in rows] == [3, 3, 3]
    u = await emit(factory, eng, kind="approval", run_id=ids["run"], source_id="u", urgent=True)
    urow = await item(factory, u["id"])
    assert urow["group_key"] != rows[0]["group_key"] and urow["count"] == 1
