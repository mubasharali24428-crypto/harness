"""Gap-closing draft G3 (batch 15 T4 holes): the session member cap counts a removed member's leftover row.

Copy to the snapshot's section1/tests/ (it imports the fixtures of test_mp_removal_leftovers.py, which must be there too) and
run with the section1 venv. Real team removal route, real session routes; the only raw SQL fills the session with
agent rows to reach the cap quickly. Pins CURRENT behaviour; no ruling.
"""

import re
from pathlib import Path

from sqlalchemy import text

from harness_identity import sessions
from tests.test_mp_removal_leftovers import _remove, _seed_scope, client  # noqa: F401
from tests.test_roster_api import _bearer, _seed_team, roster_factory  # noqa: F401
from tests import test_orgs as orgtests
from tests.test_orgs import c as org_client, factory  # noqa: F401


async def fill(factory, n):
    async with factory() as db:
        for i in range(n):
            await db.execute(text(
                "INSERT INTO session_members (id,session_id,kind,agent_id,role,display_name,status,joined_at)"
                " VALUES (:i,'s1','agent',:a,'participant','bot','active','2030-01-01')"),
                {"i": f"f{i}", "a": f"agent-{i}"})
        await db.commit()


async def active_count(factory):
    async with factory() as db:
        return (await db.execute(text(
            "SELECT count(*) FROM session_members WHERE session_id='s1' AND status='active'"))).scalar()


async def add(client, team, who, actor="boss@x.com"):
    return await client.post("/api/v1/sessions/s1/members",
                             json={"userId": team[who]["userId"], "role": "participant"},
                             headers=_bearer(team[actor]["token"]))


async def setup(client, roster_factory):
    team = await _seed_team(roster_factory, ("boss@x.com", "admin"), ("eng@x.com", "engineer"),
                            ("x1@x.com", "engineer"), ("x2@x.com", "engineer"))
    await _seed_scope(roster_factory, team)
    async with roster_factory() as db:  # the real session creation seeds the creator as `owner` (sessions.py:626+)
        await db.execute(text("UPDATE session_members SET role='owner' WHERE id='sm1'"))
        await db.commit()
    await fill(roster_factory, 98)  # eng + 98 agents = 99 active
    assert await active_count(roster_factory) == 99
    return team


def code(r):
    return r.json()["detail"]["error"]["code"]


async def test_the_cap_is_100_active_rows_and_a_dead_owner_row_counts(client, roster_factory):  # noqa: F811
    """sessions.py:36,469-472: MAX_MEMBERS = 100 counts every status='active' row, including a removed member's."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)  # eng leaves the TEAM; the session row stays active and `owner`
    assert await active_count(roster_factory) == 99
    ok = await add(client, team, "x1@x.com")
    assert ok.status_code == 201
    refused = await add(client, team, "x2@x.com")
    assert refused.status_code == 409 and code(refused) == "MEMBER_LIMIT_REACHED"
    assert await active_count(roster_factory) == 100


async def test_the_dead_owner_row_cannot_be_removed_but_can_after_a_transfer(client, roster_factory):  # noqa: F811
    """remove_member refuses the owner row (sessions.py:590-591); transfer first, then removal frees the seat."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)
    assert (await add(client, team, "x1@x.com")).status_code == 201
    eng, boss = team["eng@x.com"], team["boss@x.com"]
    stuck = await client.delete(f"/api/v1/sessions/s1/members/{eng['userId']}", headers=_bearer(boss["token"]))
    assert stuck.status_code == 409 and code(stuck) == "OWNER_CANNOT_LEAVE"
    moved = await client.post("/api/v1/sessions/s1/owner", headers=_bearer(boss["token"]), json={
        "expectedOwnerUserId": eng["userId"], "toUserId": team["x1@x.com"]["userId"]})
    assert moved.status_code == 200, moved.text
    freed = await client.delete(f"/api/v1/sessions/s1/members/{eng['userId']}", headers=_bearer(boss["token"]))
    assert freed.status_code == 204
    assert await active_count(roster_factory) == 99
    assert (await add(client, team, "x2@x.com")).status_code == 201


async def test_owner_removed_from_team_leaves_the_session_with_a_dead_owner_id(client, roster_factory):  # noqa: F811
    """After team removal the session still names the removed person as owner; an admin can still manage it, a participant cannot."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)
    boss, x1 = team["boss@x.com"], team["x1@x.com"]
    assert (await add(client, team, "x1@x.com")).status_code == 201
    async with roster_factory() as db:
        owner = (await db.execute(text("SELECT owner_user_id FROM collab_sessions WHERE id='s1'"))).scalar()
    assert owner == team["eng@x.com"]["userId"]
    admin_edit = await client.patch("/api/v1/sessions/s1", json={"title": "renamed by admin"},
                                    headers=_bearer(boss["token"]))
    assert admin_edit.status_code == 200, admin_edit.text
    member_edit = await client.patch("/api/v1/sessions/s1", json={"title": "renamed by member"},
                                     headers=_bearer(x1["token"]))
    assert member_edit.status_code == 403


async def test_transfer_to_a_removed_person_is_refused_only_when_their_row_is_not_active(client, roster_factory):  # noqa: F811
    """BAD_RECIPIENT checks the session row, not the team seat (sessions.py:1009-1011): the leftover `active` row of a
    removed team member is still an acceptable new owner."""
    team = await setup(client, roster_factory)
    boss, eng, x1 = team["boss@x.com"], team["eng@x.com"], team["x1@x.com"]
    assert (await add(client, team, "x1@x.com")).status_code == 201
    r = await client.post("/api/v1/sessions/s1/owner", headers=_bearer(boss["token"]), json={
        "expectedOwnerUserId": eng["userId"], "toUserId": x1["userId"]})
    assert r.status_code == 200
    # eng is now a participant; remove eng from the TEAM, then try to hand the session back to the dead row
    await _remove(client, roster_factory, team)
    back = await client.post("/api/v1/sessions/s1/owner", headers=_bearer(boss["token"]), json={
        "expectedOwnerUserId": x1["userId"], "toUserId": eng["userId"]})
    assert back.status_code == 200, back.text  # the dead seat becomes owner again


def test_workspaces_have_no_member_cap_only_a_per_team_workspace_cap():
    """Printed grep (workspaces.py): the only MAX_/cap names are about workspaces per team, none about members or seats."""
    src = (Path(sessions.__file__).parent / "workspaces.py").read_text()
    caps = sorted(set(re.findall(r"\b(?:MAX|DEFAULT_MAX)_[A-Z_]*\b", src)))  # the SQL aggregate MAX(...) is not a cap
    for i, line in enumerate(src.splitlines(), 1):
        if re.search(r"MAX_|COUNT\(\*\)|member|seat", line, re.I):
            print(f"GREP workspaces.py:{i}: {line.strip()}")
    assert caps == ["DEFAULT_MAX_PER_TEAM"]
    assert not re.search(r"MEMBER[S]?_LIMIT|MAX_MEMBERS|seat", src, re.I)


async def test_dead_rows_are_listed_with_access_lost(client, roster_factory):  # noqa: F811
    """sessions.py:448-456: the roster adds has_access from the team seat, exposed as accessLost."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)
    r = await client.get("/api/v1/sessions/s1/members", headers=_bearer(team["boss@x.com"]["token"]))
    assert r.status_code == 200, r.text
    dead = [m for m in r.json()["items"] if m["userId"] == team["eng@x.com"]["userId"]]
    assert len(dead) == 1 and dead[0]["accessLost"] is True and dead[0]["status"] == "active"
    w = await client.get("/api/v1/workspaces/w1/members", headers=_bearer(team["boss@x.com"]["token"]))
    assert any(m["userId"] == team["eng@x.com"]["userId"] for m in w.json()["items"])


async def test_remaining_member_cannot_use_owner_only_routes_after_owner_removed(client, roster_factory):  # noqa: F811
    """sessions.py:995 need='manage': only a team admin can manage a session whose owner is gone."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)
    x1, boss = team["x1@x.com"], team["boss@x.com"]
    assert (await add(client, team, "x1@x.com")).status_code == 201
    checks = [
        await client.patch("/api/v1/sessions/s1", json={"title": "renamed"}, headers=_bearer(x1["token"])),
        await client.post("/api/v1/sessions/s1/members", json={
            "userId": team["x2@x.com"]["userId"], "role": "participant"}, headers=_bearer(x1["token"])),
        await client.post("/api/v1/sessions/s1/delete", json={"reason": "gone"}, headers=_bearer(x1["token"])),
    ]
    assert [c.status_code for c in checks] == [403, 403, 403], [c.text for c in checks]
    assert (await client.patch("/api/v1/sessions/s1", json={"title": "admin rename"},
                               headers=_bearer(boss["token"]))).status_code == 200


async def test_workspace_last_owner_guard_then_dead_row_can_be_removed(client, roster_factory):  # noqa: F811
    """workspaces.py:715-720 LAST_OWNER counts owner rows; once another owner exists the dead row is removable."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)
    boss = team["boss@x.com"]
    async with roster_factory() as db:
        await db.execute(text("UPDATE workspace_members SET role='owner' WHERE workspace_id='w1'"))
        await db.commit()
    dead = team["eng@x.com"]["userId"]
    stuck = await client.delete(f"/api/v1/workspaces/w1/members/{dead}", headers=_bearer(boss["token"]))
    assert stuck.status_code == 409 and code(stuck) == "LAST_OWNER"
    put = await client.put(f"/api/v1/workspaces/w1/members/{boss['userId']}",
                           json={"role": "owner"}, headers=_bearer(boss["token"]))
    assert put.status_code == 200, put.text
    freed = await client.delete(f"/api/v1/workspaces/w1/members/{dead}", headers=_bearer(boss["token"]))
    assert freed.status_code == 204
    async with roster_factory() as db:
        assert (await db.execute(text("SELECT count(*) FROM workspace_members WHERE user_id=:u"),
                                 {"u": dead})).scalar() == 0


async def test_re_seating_reactivates_the_old_row_with_the_role_from_the_add(client, roster_factory):  # noqa: F811
    """sessions.py:463-477: the add route finds the leftover row and reactivates it with the NEW role; no invite."""
    team = await setup(client, roster_factory)
    await _remove(client, roster_factory, team)
    eng = team["eng@x.com"]
    async with roster_factory() as db:
        await db.execute(text(
            "INSERT INTO team_members (id,team_id,user_id,display_name,member_type,role)"
            " VALUES ('fresh',:t,:u,'eng','HUMAN','ENGINEER')"),
            {"t": team["teamId"], "u": eng["userId"]})
        await db.commit()
    r = await add(client, team, "eng@x.com")
    assert r.status_code == 201, r.text
    async with roster_factory() as db:
        rows = (await db.execute(text(
            "SELECT id, role, status FROM session_members WHERE user_id=:u"),
            {"u": eng["userId"]})).all()
    assert len(rows) == 1 and rows[0][0] == "sm1" and rows[0][1] == "participant" and rows[0][2] == "active"


async def test_org_members_leftover_is_still_listed(org_client, factory):  # noqa: F811
    """orgs.py:793-800 filters removed_at, not the team seat; team removal (teams_api.py) never sets it."""
    owner = await orgtests.user(factory, "owner@o.io")
    eng = await orgtests.user(factory, "eng@o.io", role="engineer")
    eng["email"] = "eng@o.io"
    oid = await orgtests.mk_org(org_client, owner, "acme")
    await orgtests.join(org_client, oid, owner, eng)
    async with factory() as db:  # stand-in for the real team removal: no orgs router touches org_members
        await db.execute(text("UPDATE team_members SET removed_at='2030-01-01' WHERE user_id=:u"),
                         {"u": eng["id"]})
        await db.commit()
    r = await org_client.get(f"/api/v1/orgs/{oid}/members", headers=owner["h"])
    assert r.status_code == 200, r.text
    assert any(m["userId"] == eng["id"] for m in r.json()["items"])

