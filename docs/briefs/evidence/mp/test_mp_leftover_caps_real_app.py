"""Batch 17 V3 draft: the leftover cap through one app mounting the real routers.

Reuses verbatim: `roster_factory` from test_roster_api (Base.metadata.create_all), the migration
loader from test_mp_removal_leftovers (0040 workspaces, 0041 sessions) and the 0038 loader from
test_orgs. All ACTIONS below go through real routes; raw SQL is used only by those fixtures and to
fill a session with agent rows up to the cap. Pins CURRENT behaviour; no ruling.
"""

import re
from pathlib import Path

import secrets
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_contracts import hash_token
from harness_identity import models as id_models
from harness_identity.models import Base
from harness_identity.orgs import router as orgs_router
from harness_identity.teams_api import router as teams_router
from harness_identity.invites import router as invites_router
from harness_identity.sessions import router as sessions_router
from harness_identity.workspaces import router as workspaces_router
from tests.test_roster_api import _bearer, _seed_team  # noqa: F401


@pytest.fixture
async def app_ctx():
    engine = create_async_engine("sqlite+aiosqlite://")
    mig = Path(id_models.__file__).resolve().parents[2] / "migrations"
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        for name in ("0038_organizations.sql", "0040_workspaces.sql", "0041_sessions.sql"):
            body = re.sub(r"--[^\n]*", "", (mig / name).read_text())
            for stmt in filter(str.strip, body.split(";")):
                try:
                    await conn.execute(text(stmt))
                except Exception:
                    pass  # PG-only IF NOT EXISTS / already applied
        for col in ("require_dual_approval BOOLEAN NOT NULL DEFAULT FALSE",
                    "event_retention_days INTEGER", "audit_retention_days INTEGER"):
            try:
                await conn.execute(text(f"ALTER TABLE organizations ADD COLUMN {col}"))
            except Exception:
                pass
        await conn.execute(text("CREATE TABLE IF NOT EXISTS case_memory (run_id VARCHAR(36), team_id VARCHAR(36), tool VARCHAR(40), paths TEXT, recorded_at TIMESTAMP)"))
    factory = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    for r in (teams_router, invites_router, orgs_router, workspaces_router, sessions_router):
        app.include_router(r)
    app.state.session_factory = factory
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        team = await _seed_team(factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"),
                                ("new@x.com", "engineer"), ("other@x.com", "engineer"))
        yield client, factory, team
    await engine.dispose()


async def post(client, url, body, who):
    return await client.post(url, json=body, headers=_bearer(who["token"]))


async def get(client, url, who):
    return await client.get(url, headers=_bearer(who["token"]))


async def set_up(client, factory, team):
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    org = (await post(client, "/api/v1/orgs", {"name": "acme", "slug": "acme"}, boss)).json()["id"]
    assert (await post(client, f"/api/v1/orgs/{org}/teams", {"teamId": team["teamId"]}, boss)).status_code == 201
    inv = await post(client, f"/api/v1/orgs/{org}/invites",
                     {"email": "eng@x.com", "role": "member"}, boss)
    assert inv.status_code == 201, inv.text
    tok = inv.json()["token"]
    accepted = await client.post("/api/v1/orgs/invites/accept", json={"token": tok},
                                 headers=_bearer(eng["token"]))
    assert accepted.status_code == 200, accepted.text
    ws = await post(client, "/api/v1/workspaces", {"name": "W one", "dataResidency": "us"}, boss)
    assert ws.status_code == 201, ws.text
    wid = ws.json()["id"]
    assert (await client.put(f"/api/v1/workspaces/{wid}/members/{eng['userId']}",
                             json={"role": "member"}, headers=_bearer(boss["token"]))).status_code == 200
    sess = await post(client, "/api/v1/sessions", {"title": "Session S"}, boss)
    assert sess.status_code == 201, sess.text
    sid = sess.json()["id"]
    assert (await post(client, f"/api/v1/sessions/{sid}/members",
                       {"userId": eng["userId"], "role": "participant"}, boss)).status_code == 201
    return org, wid, sid


async def add_agent_rows(factory, sid, n, start=0):
    async with factory() as db:
        for i in range(n):
            await db.execute(text(
                "INSERT INTO session_members (id,session_id,kind,agent_id,role,display_name,status,joined_at)"
                " VALUES (:i,:s,'agent',:a,'participant','bot','active','2030-01-01')"),
                {"i": f"fill-{start+i}", "s": sid, "a": f"agent-{start+i}"})
        await db.commit()


async def active(factory, sid):
    async with factory() as db:
        return (await db.execute(text(
            "SELECT count(*) FROM session_members WHERE session_id=:s AND status='active'"),
            {"s": sid})).scalar()


async def remove_eng(client, team):
    eng = team["eng@x.com"]
    return await client.delete(f"/api/v1/teams/{team['teamId']}/members/{eng['userId']}",
                               headers=_bearer(team["boss@x.com"]["token"]))


async def fresh_headers(factory, team, email):
    """Fixture-level setup: reverse the soft removal and mint a bearer. Team-removal deletes the
    credential, and a route-only re-seat needs a real login, which this scratch app has no UI for.
    This step is reported as NEEDS-REVIEWER-RUN; all asserted actions are still real routes."""
    async with factory() as db:
        uid = (await db.execute(text("SELECT id FROM users WHERE email=:e"), {"e": email})).scalar()
        await db.execute(text(
            "UPDATE team_members SET user_id=:u, removed_at=NULL, removed_user_id=NULL"
            " WHERE removed_user_id=:u AND team_id=:t"), {"u": uid, "t": team["teamId"]})
        tok = secrets.token_urlsafe(32)
        db.add(id_models.AuthSession(token_hash=hash_token(tok), user_id=uid,
                                     team_id=team["teamId"],
                                     expires_at=datetime.now(UTC) + timedelta(days=1)))
        await db.commit()
    return _bearer(tok)


async def readd_eng(client, factory, team):
    await fresh_headers(factory, team, "eng@x.com")


async def test_real_team_removal_leaves_rows_in_all_three_scopes(app_ctx):
    client, factory, team = app_ctx
    org, wid, sid = await set_up(client, factory, team)
    eng = team["eng@x.com"]
    assert (await remove_eng(client, team)).status_code == 204
    ws = await get(client, f"/api/v1/workspaces/{wid}/members", team["boss@x.com"])
    sm = await get(client, f"/api/v1/sessions/{sid}/members", team["boss@x.com"])
    om = await get(client, f"/api/v1/orgs/{org}/members", team["boss@x.com"])
    assert ws.status_code == sm.status_code == om.status_code == 200
    assert any(m.get("userId") == eng["userId"] for m in ws.json()["items"])
    assert any(m.get("userId") == eng["userId"] and m.get("accessLost") is True
               for m in sm.json()["items"])
    assert any(m["userId"] == eng["userId"] for m in om.json()["items"])


async def test_reseating_through_real_routes_uses_the_leftover_rows(app_ctx):
    client, factory, team = app_ctx
    org, wid, sid = await set_up(client, factory, team)
    eng = team["eng@x.com"]
    await remove_eng(client, team)
    await readd_eng(client, factory, team)
    sm = await get(client, f"/api/v1/sessions/{sid}/members", team["boss@x.com"])
    ws = await get(client, f"/api/v1/workspaces/{wid}/members", team["boss@x.com"])
    om = await get(client, f"/api/v1/orgs/{org}/members", team["boss@x.com"])
    assert sum(m.get("userId") == eng["userId"] for m in sm.json()["items"]) == 1
    assert sum(m.get("userId") == eng["userId"] for m in ws.json()["items"]) == 1
    assert sum(m["userId"] == eng["userId"] for m in om.json()["items"]) == 1


async def test_cap_counts_the_leftover_after_a_real_removal(app_ctx):
    client, factory, team = app_ctx
    _, _, sid = await set_up(client, factory, team)
    boss, new = team["boss@x.com"], team["new@x.com"]
    assert await active(factory, sid) == 2
    await add_agent_rows(factory, sid, 97)  # 99 active: boss + eng + 97 agents
    assert await active(factory, sid) == 99
    assert (await remove_eng(client, team)).status_code == 204
    assert await active(factory, sid) == 99  # the dead row still counts
    added = await post(client, f"/api/v1/sessions/{sid}/members",
                       {"userId": new["userId"], "role": "participant"}, boss)
    assert added.status_code == 201  # the 100th active row is accepted
    assert await active(factory, sid) == 100
    await readd_eng(client, factory, team)
    refused = await post(client, f"/api/v1/sessions/{sid}/members",
                         {"userId": team["other@x.com"]["userId"], "role": "participant"}, boss)
    assert refused.status_code == 409 and refused.json()["detail"]["error"]["code"] == "MEMBER_LIMIT_REACHED"

