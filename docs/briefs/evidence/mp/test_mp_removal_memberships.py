"""Batch 14 S2 draft: what the real team-removal route does (section1).

Copy to the snapshot's section1/tests/ and run with the section1 venv. Uses the real
roster fixtures from test_roster_api.py / test_member_soft_remove.py. Pins current
behaviour; no ruling.
"""

from pathlib import Path

import pytest
from sqlalchemy import text
from harness_identity import models as id_models

from tests.test_member_soft_remove import _seat_row  # noqa: F401
from tests.test_roster_api import _bearer, _seed_team, roster_client, roster_factory  # noqa: F401


async def _count(factory, sql, **kw):
    async with factory() as db:
        return (await db.execute(text(sql), kw)).scalar()


async def _seed_memberships(factory, user_id, team_id):
    mig = Path(id_models.__file__).resolve().parents[2] / "migrations"
    statements = []
    for name in ("0038_organizations.sql", "0040_workspaces.sql", "0041_sessions.sql", "0042_presence.sql", "0046_notifications.sql"):
        body = "\n".join(l for l in (mig / name).read_text().splitlines()
                          if not l.lstrip().startswith("--"))
        statements += [x.strip() for x in body.split(";") if x.strip()]
    async with factory() as db:
        for stmt in statements:
            try:
                await db.execute(text(stmt))
            except Exception:
                pass  # table already present in this fixture
        await db.execute(text(
            "INSERT INTO collab_sessions (id, team_id, title, owner_user_id, state, created_at, updated_at)"
            " VALUES ('s1', :t, 'title', :u, 'active', '2030-01-01', '2030-01-01')"),
            {"t": team_id, "u": user_id})
        await db.execute(text(
            "INSERT INTO session_members (id, session_id, kind, user_id, role, display_name, status, joined_at)"
            " VALUES ('sm1','s1','user',:u,'participant','eng','active','2030-01-01')"),
            {"u": user_id})
        await db.execute(text(
            "INSERT INTO workspaces (id, team_id, name, name_key, owner_user_id, created_at, updated_at)"
            " VALUES ('w1', :t, 'W', 'w', :u, '2030-01-01', '2030-01-01')"),
            {"t": team_id, "u": user_id})
        await db.execute(text(
            "INSERT INTO workspace_members (workspace_id, user_id, role, created_at)"
            " VALUES ('w1',:u,'member','2030-01-01')"), {"u": user_id})
        await db.execute(text(
            "INSERT INTO organizations (id, name, slug, created_at)"
            " VALUES ('o1','Org','org','2030-01-01')"))
        await db.execute(text(
            "INSERT INTO org_members (org_id, user_id, role, created_at)"
            " VALUES ('o1',:u,'member','2030-01-01')"), {"u": user_id})
        await db.execute(text(
            "INSERT INTO notification_inbox (id,team_id,user_id,kind,source_kind,source_id,"
            "group_key,summary_code,created_at,updated_at) VALUES"
            " ('n1',:t,:u,'approval','approval','a1','g','approval_requested',"
            " '2030-01-01','2030-01-01')"), {"t": team_id, "u": user_id})
        await db.execute(text(
            "INSERT INTO presence_records (scope_kind,scope_id,team_id,user_id,device_id,state,"
            "last_seen,expires_at) VALUES ('run','r1',:t,:u,'d1','online',"
            " '2030-01-01','2030-01-02')"), {"t": team_id, "u": user_id})
        await db.commit()


async def _removed(client, factory, team):
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    url = f"/api/v1/teams/{team['teamId']}/members/{eng['userId']}"
    r = await client.delete(url, headers=_bearer(boss["token"]))
    assert r.status_code == 204, r.text
    return eng


async def test_real_removal_nulls_the_seat_and_revokes_sessions(roster_factory, roster_client):
    """pins current behaviour: the seat becomes a dead row and auth sessions are deleted."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    eng = await _removed(roster_client, roster_factory, team)
    seat = await _seat_row(roster_factory, eng["memberId"])
    assert seat.user_id is None and seat.removed_at is not None
    assert seat.removed_user_id == eng["userId"]
    assert await _count(roster_factory,
        "SELECT count(*) FROM auth_sessions WHERE user_id=:u", u=eng["userId"]) == 0


async def test_real_removal_keeps_session_workspace_and_org_rows(roster_factory, roster_client):
    """pins current behaviour: removal revokes credentials but leaves the other membership rows."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    eng = team["eng@x.com"]
    await _seed_memberships(roster_factory, eng["userId"], team["teamId"])
    await _removed(roster_client, roster_factory, team)
    observed = []
    for t in ("session_members", "workspace_members", "org_members"):
        observed.append(await _count(roster_factory,
            f"SELECT count(*) FROM {t} WHERE user_id=:u", u=eng["userId"]))
    assert tuple(observed) == (1, 1, 1), observed


async def test_real_removal_keeps_run_data_and_inbox_rows(roster_factory, roster_client):
    """pins current behaviour: run-side and notification rows are not deleted by team removal."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    eng = team["eng@x.com"]
    await _seed_memberships(roster_factory, eng["userId"], team["teamId"])
    await _removed(roster_client, roster_factory, team)
    assert await _count(roster_factory,
        "SELECT count(*) FROM notification_inbox WHERE user_id=:u", u=eng["userId"]) == 1
    assert await _count(roster_factory,
        "SELECT count(*) FROM presence_records WHERE user_id=:u", u=eng["userId"]) == 1


async def test_re_seating_the_same_user_gives_a_fresh_active_seat(roster_factory, roster_client):
    """pins current behaviour: a fresh seat is inserted; the dead row stays."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    eng = await _removed(roster_client, roster_factory, team)
    async with roster_factory() as db:
        await db.execute(text(
            "INSERT INTO team_members (id,team_id,user_id,display_name,member_type,role)"
            " VALUES ('fresh',:t,:u,'eng','HUMAN','VIEWER')"),
            {"t": team["teamId"], "u": eng["userId"]})
        await db.commit()
    assert await _count(roster_factory,
        "SELECT count(*) FROM team_members WHERE user_id=:u OR removed_user_id=:u",
        u=eng["userId"]) == 2
    assert await _count(roster_factory,
        "SELECT count(*) FROM team_members WHERE user_id=:u AND removed_at IS NULL",
        u=eng["userId"]) == 1
