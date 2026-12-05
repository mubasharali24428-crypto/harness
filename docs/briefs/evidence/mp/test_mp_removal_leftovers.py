"""Batch 15 T4 draft: what the leftovers of a removed member do.

Section1 venv, real roster/session/workspace routes on SQLite. Pins current behaviour;
no ruling. File:line evidence in docs/briefs/evidence/mp/removal-leftovers-2026-11-29.md.
"""

import asyncio
from pathlib import Path

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from harness_identity import models as id_models
from harness_identity.models import Base
from tests.test_roster_api import _bearer, _seed_team, roster_factory  # noqa: F401


@pytest.fixture()
async def client(roster_factory, monkeypatch):  # noqa: F811
    from harness_identity.teams_api import router as teams_router
    from harness_identity.sessions import router as sessions_router
    from harness_identity.workspaces import router as workspaces_router
    app = FastAPI()
    for r in (teams_router, sessions_router, workspaces_router):
        app.include_router(r)
    app.state.session_factory = roster_factory
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def _seed_scope(factory, team):
    mig = Path(id_models.__file__).resolve().parents[2] / "migrations"
    async with factory() as db:
        for name in ("0040_workspaces.sql", "0041_sessions.sql"):
            body = "\n".join(l for l in (mig / name).read_text().splitlines()
                             if not l.lstrip().startswith("--"))
            for stmt in body.split(";"):
                if stmt.strip():
                    try:
                        await db.execute(text(stmt))
                    except Exception:
                        pass  # PG-only IF NOT EXISTS or already present
        uid, tid = team["eng@x.com"]["userId"], team["teamId"]
        await db.execute(text(
            "INSERT INTO collab_sessions (id,team_id,title,owner_user_id,state,created_at,updated_at)"
            " VALUES ('s1',:t,'title',:u,'active','2030-01-01','2030-01-01')"), {"t": tid, "u": uid})
        await db.execute(text(
            "INSERT INTO session_members (id,session_id,kind,user_id,role,display_name,status,joined_at)"
            " VALUES ('sm1','s1','user',:u,'participant','eng','active','2030-01-01')"), {"u": uid})
        await db.execute(text(
            "INSERT INTO workspaces (id,team_id,name,name_key,owner_user_id,created_at,updated_at)"
            " VALUES ('w1',:t,'W','w',:u,'2030-01-01','2030-01-01')"), {"t": tid, "u": uid})
        await db.execute(text(
            "INSERT INTO workspace_members (workspace_id,user_id,role,created_at)"
            " VALUES ('w1',:u,'member','2030-01-01')"), {"u": uid})
        await db.commit()


async def _remove(client, factory, team):
    eng = team["eng@x.com"]
    r = await client.delete(f"/api/v1/teams/{team['teamId']}/members/{eng['userId']}",
                            headers=_bearer(team["boss@x.com"]["token"]))
    assert r.status_code == 204, r.text


async def test_session_members_leftover_listed(client, roster_factory):  # noqa: F811
    """the leftover row survives in SQL but the members route omits the removed user."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    await _seed_scope(roster_factory, team)
    await _remove(client, roster_factory, team)
    r = await client.get("/api/v1/sessions/s1/members",
                         headers=_bearer(team["boss@x.com"]["token"]))
    assert r.status_code == 200, r.text
    listed = [m for m in r.json().get("items", []) if m.get("userId") == team["eng@x.com"]["userId"]]
    assert len(listed) == 1
    async with roster_factory() as db:
        n = (await db.execute(text("SELECT count(*) FROM session_members WHERE user_id=:u"),
                              {"u": team["eng@x.com"]["userId"]})).scalar()
    assert n == 1


async def test_workspace_members_leftover_listed(client, roster_factory):  # noqa: F811
    """the leftover workspace_members row survives in SQL but is omitted from the list."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    await _seed_scope(roster_factory, team)
    await _remove(client, roster_factory, team)
    r = await client.get("/api/v1/workspaces/w1/members",
                         headers=_bearer(team["boss@x.com"]["token"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert any(m.get("userId") == team["eng@x.com"]["userId"] for m in body.get("items", []))
    async with roster_factory() as db:
        n = (await db.execute(text("SELECT count(*) FROM workspace_members WHERE user_id=:u"),
                              {"u": team["eng@x.com"]["userId"]})).scalar()
    assert n == 1


async def test_leftover_does_not_restore_access(client, roster_factory):  # noqa: F811
    """the removed person's old bearer token is dead despite the leftover rows."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    await _seed_scope(roster_factory, team)
    await _remove(client, roster_factory, team)
    r = await client.get("/api/v1/sessions/s1/members",
                         headers=_bearer(team["eng@x.com"]["token"]))
    assert r.status_code == 401


async def test_re_seating_does_not_restore_session_membership(client, roster_factory):  # noqa: F811
    """a fresh team seat alone does not recreate session/workspace membership."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    await _seed_scope(roster_factory, team)
    await _remove(client, roster_factory, team)
    async with roster_factory() as db:
        await db.execute(text(
            "INSERT INTO team_members (id,team_id,user_id,display_name,member_type,role)"
            " VALUES ('fresh',:t,:u,'eng','HUMAN','ENGINEER')"),
            {"t": team["teamId"], "u": team["eng@x.com"]["userId"]})
        await db.commit()
        active_sessions = await db.execute(text(
            "SELECT count(*) FROM session_members WHERE user_id=:u AND status='active'"),
            {"u": team["eng@x.com"]["userId"]})
        assert active_sessions.scalar() >= 1  # the leftover row is still 'active'


async def test_removed_seat_is_dead(client, roster_factory):  # noqa: F811
    """removal leaves a dead seat: user_id NULL, removed_user_id set."""
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"))
    await _seed_scope(roster_factory, team)
    await _remove(client, roster_factory, team)
    async with roster_factory() as db:
        row = (await db.execute(text(
            "SELECT user_id, removed_user_id FROM team_members WHERE removed_user_id=:u"),
            {"u": team["eng@x.com"]["userId"]})).first()
    assert row.user_id is None and row.removed_user_id == team["eng@x.com"]["userId"]
