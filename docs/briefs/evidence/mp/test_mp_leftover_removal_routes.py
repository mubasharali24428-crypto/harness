"""Batch 18 W2 draft: routes that close a removed member's leftover rows.

Reuses the batch-17 V3 scratch app and helpers verbatim. ALL asserted actions are real routes;
raw SQL is used only by the inherited fixtures, to seed agent rows and to read rows back.
Cells: session manager DELETE, idempotence, owner leftover, workspace/org DELETE + LAST_OWNER,
cap after the seat is freed, and re-seat placement. No production edit; no ruling.
Copy to the snapshot's section1/tests.
"""

import json

import pytest
from sqlalchemy import text

from tests.test_mp_leftover_caps_real_app import (  # noqa: F401
    app_ctx, post, get, set_up, add_agent_rows, active, remove_eng, fresh_headers, readd_eng)
from tests.test_roster_api import _bearer, _seed_team
from harness_identity.models import Base


def err(r):
    return r.json()["detail"]["error"]["code"]


async def sm_row(factory, sid, uid):
    async with factory() as db:
        rs = (await db.execute(
            text("SELECT status, left_at, role FROM session_members"
                 " WHERE session_id=:s AND (user_id=:u OR agent_id=:u)"),
            {"s": sid, "u": uid})).mappings().all()
    return [(r["status"], r["left_at"], r["role"]) for r in rs]


async def audit_details(factory, action):
    async with factory() as db:
        rs = (await db.execute(
            text("SELECT detail FROM audit_log WHERE action=:a ORDER BY seq"),
            {"a": action})).mappings().all()
    return [json.loads(r["detail"]) for r in rs]


@pytest.mark.asyncio
async def test_session_manager_delete_closes_the_leftover(app_ctx):
    client, factory, team = app_ctx
    org, wid, sid = await set_up(client, factory, team)
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    assert (await remove_eng(client, team)).status_code == 204
    assert await active(factory, sid) == 2 and len(await sm_row(factory, sid, eng["userId"])) == 1

    r = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                            headers=_bearer(boss["token"]))
    assert r.status_code == 204
    rows = await sm_row(factory, sid, eng["userId"])
    assert len(rows) == 1 and rows[0][0] == "removed" and rows[0][1] is not None
    assert rows[0][2] == "participant"
    assert await active(factory, sid) == 1  # 99 -> 98 with 97 agent rows
    roster = await get(client, f"/api/v1/sessions/{sid}/members", boss)
    hit = [m for m in roster.json()["items"] if m.get("userId") == eng["userId"]]
    assert len(hit) == 1 and hit[0]["accessLost"] is True
    details = await audit_details(factory, "session.member_removed")
    assert len(details) == 1 and details[0]["after"]["status"] == "removed"
    assert details[0]["leaderCleared"] is False and "before" in details[0]


@pytest.mark.asyncio
async def test_second_session_delete_is_idempotent_204(app_ctx):
    client, factory, team = app_ctx
    _, _, sid = await set_up(client, factory, team)
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    await remove_eng(client, team)
    assert (await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                headers=_bearer(boss["token"]))).status_code == 204
    before = await sm_row(factory, sid, eng["userId"])
    r = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                            headers=_bearer(boss["token"]))
    assert r.status_code == 204
    assert await sm_row(factory, sid, eng["userId"]) == before
    assert len(await audit_details(factory, "session.member_removed")) == 1


@pytest.mark.asyncio
async def test_owner_leftover_needs_a_transfer_first(app_ctx):
    """Non-org team: no step-up, so the real owner-transfer route can be probed here."""
    client, factory, _ = app_ctx
    t = await _seed_team(factory, ("adm2@x.com", "admin"), ("eng2@x.com", "engineer"),
                         ("eng3@x.com", "engineer"))
    adm, eng = t["adm2@x.com"], t["eng2@x.com"]
    sid = (await client.post("/api/v1/sessions", json={"title": "Owner S"},
                             headers=_bearer(adm["token"]))).json()["id"]
    assert (await client.post(f"/api/v1/sessions/{sid}/members",
                              json={"userId": eng["userId"], "role": "participant"},
                              headers=_bearer(adm["token"]))).status_code == 201
    tr = await client.post(f"/api/v1/sessions/{sid}/owner",
                           json={"toUserId": eng["userId"], "expectedOwnerUserId": adm["userId"]},
                           headers=_bearer(adm["token"]))
    assert tr.status_code == 200, tr.text
    assert (await client.delete(f"/api/v1/teams/{t['teamId']}/members/{eng['userId']}",
                                headers=_bearer(adm["token"]))).status_code == 204
    assert (await sm_row(factory, sid, eng["userId"]))[0][2] == "owner"

    manager = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                  headers=_bearer(adm["token"]))
    assert manager.status_code == 409 and err(manager) == "OWNER_CANNOT_LEAVE"
    hdr = await fresh_headers(factory, t, "eng2@x.com")  # team removal revoked the bearer
    selfie = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}", headers=hdr)
    assert selfie.status_code == 409 and err(selfie) == "OWNER_CANNOT_LEAVE"

    back = await client.post(f"/api/v1/sessions/{sid}/owner",
                             json={"toUserId": adm["userId"], "expectedOwnerUserId": eng["userId"]},
                             headers=_bearer(adm["token"]))
    assert back.status_code == 200, back.text
    freed = await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                headers=_bearer(adm["token"]))
    assert freed.status_code == 204
    assert (await sm_row(factory, sid, eng["userId"]))[0][0] == "removed"


@pytest.mark.asyncio
async def test_workspace_delete_closes_leftover_and_last_owner_guard(app_ctx):
    client, factory, team = app_ctx
    org, wid, sid = await set_up(client, factory, team)
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    await remove_eng(client, team)
    r = await client.delete(f"/api/v1/workspaces/{wid}/members/{eng['userId']}",
                            headers=_bearer(boss["token"]))
    assert r.status_code == 204
    async with factory() as db:
        n = (await db.execute(text("SELECT count(*) FROM workspace_members"
                                   " WHERE workspace_id=:w AND user_id=:u"),
                              {"w": wid, "u": eng["userId"]})).scalar()
    assert n == 0
    guard = await client.delete(f"/api/v1/workspaces/{wid}/members/{boss['userId']}",
                                headers=_bearer(boss["token"]))
    assert guard.status_code == 409 and err(guard) == "LAST_OWNER"


@pytest.mark.asyncio
async def test_org_delete_closes_leftover_and_last_owner_guard(app_ctx):
    client, factory, team = app_ctx
    org, wid, sid = await set_up(client, factory, team)
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    await remove_eng(client, team)
    r = await client.delete(f"/api/v1/orgs/{org}/members/{eng['userId']}",
                            headers=_bearer(boss["token"]))
    assert r.status_code == 204
    async with factory() as db:
        n = (await db.execute(text("SELECT count(*) FROM org_members"
                                   " WHERE org_id=:o AND user_id=:u AND removed_at IS NULL"),
                              {"o": org, "u": eng["userId"]})).scalar()
    assert n == 0
    guard = await client.delete(f"/api/v1/orgs/{org}/members/{boss['userId']}",
                                headers=_bearer(boss["token"]))
    assert guard.status_code == 409 and err(guard) == "LAST_OWNER"


@pytest.mark.asyncio
async def test_cap_after_the_leftover_seat_is_freed(app_ctx):
    client, factory, team = app_ctx
    _, _, sid = await set_up(client, factory, team)
    boss, eng, new, other = (team["boss@x.com"], team["eng@x.com"],
                             team["new@x.com"], team["other@x.com"])
    await add_agent_rows(factory, sid, 97)
    assert await active(factory, sid) == 99
    await remove_eng(client, team)
    assert await active(factory, sid) == 99
    assert (await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                headers=_bearer(boss["token"]))).status_code == 204
    assert await active(factory, sid) == 98
    for who in (new, other):
        r = await post(client, f"/api/v1/sessions/{sid}/members",
                       {"userId": who["userId"], "role": "participant"}, boss)
        assert r.status_code == 201, r.text
    assert await active(factory, sid) == 100
    await readd_eng(client, factory, team)
    refused = await post(client, f"/api/v1/sessions/{sid}/members",
                         {"userId": eng["userId"], "role": "participant"}, boss)
    assert refused.status_code == 409 and err(refused) == "MEMBER_LIMIT_REACHED"
    assert [x[0] for x in await sm_row(factory, sid, eng["userId"])] == ["removed"]


@pytest.mark.asyncio
async def test_reseat_after_close_reuses_the_same_row(app_ctx):
    client, factory, team = app_ctx
    _, _, sid = await set_up(client, factory, team)
    boss, eng = team["boss@x.com"], team["eng@x.com"]
    await remove_eng(client, team)
    assert (await client.delete(f"/api/v1/sessions/{sid}/members/{eng['userId']}",
                                headers=_bearer(boss["token"]))).status_code == 204
    before = await sm_row(factory, sid, eng["userId"])
    assert before[0][0] == "removed"
    await readd_eng(client, factory, team)  # fixture-level team re-seat: NEEDS-REVIEWER-RUN
    r = await post(client, f"/api/v1/sessions/{sid}/members",
                   {"userId": eng["userId"], "role": "participant"}, boss)
    assert r.status_code == 201 and r.json()["changed"] is True
    after = await sm_row(factory, sid, eng["userId"])
    assert len(after) == 1 and after[0][0] == "active" and after[0][1] is None
