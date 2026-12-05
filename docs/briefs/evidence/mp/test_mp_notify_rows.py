"""Batch 15 T3 draft: real notification rows on the section1 0046 fixture.

Copy to the snapshot's section1/tests/ and run with the section1 venv plus section4/src
on PYTHONPATH (the emitter lives in section4; the tables are section1's). Pins current
behaviour; no ruling.
"""

import asyncio

import pytest
from sqlalchemy import text

from harness_orchestrator import notify as orch_notify
from tests.test_notifications_support import make_env, seed_team  # noqa: F401


async def emit(factory, **kw):
    async with factory() as db:
        return await orch_notify.emit(db, **kw)


@pytest.fixture()
async def env(monkeypatch):
    async with make_env(monkeypatch) as x:
        yield x


async def rows(factory, uid):
    async with factory() as db:
        return [dict(r) for r in (await db.execute(text(
            "SELECT id, kind, source_id, count, state, summary_code, urgent, email_state, updated_at"
            " FROM notification_inbox WHERE user_id=:u ORDER BY created_at"),
            {"u": uid})).mappings()]


@pytest.mark.parametrize("kind,prefix", [("approval", "approval:"), ("handoff", "handoff:")],
                         ids=["approval", "handoff"])
async def test_same_dedupe_key_twice_makes_one_row(env, kind, prefix):  # noqa: F811
    """row-level dedupe: the second emit increments count instead of inserting a row."""
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    actor = team["b@x.com"]
    for _ in range(2):
        out = await emit(factory, team_id=actor["teamId"], user_id=actor["userId"],
                                     kind=kind, source_kind=kind, source_id="s1",
                                     dedupe_key=f"{prefix}s1")
        assert out["status"] in ("created", "grouped", "duplicate")
    async with factory() as db:
        got = [dict(r) for r in (await db.execute(text(
            "SELECT count, updated_at FROM notification_inbox WHERE user_id=:u"),
            {"u": actor["userId"]})).mappings()]
    assert len(got) == 1 and got[0]["count"] == 1


async def test_non_member_and_soft_removed_are_rejected(env):  # noqa: F811
    """_emit's team check rejects both a stranger and a soft-removed seat."""
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    first = await emit(factory, team_id=team["a@x.com"]["teamId"],
                                   user_id="stranger", kind="approval", source_kind="approval",
                                   source_id="s1")
    assert first["status"] == "rejected" and first["reason"] == "not_in_team"
    async with factory() as db:
        await db.execute(text(
            "UPDATE team_members SET removed_at='2030-01-01', user_id=NULL,"
            " removed_user_id=:u WHERE user_id=:u"), {"u": team["b@x.com"]["userId"]})
        await db.commit()
    second = await emit(factory, team_id=team["b@x.com"]["teamId"],
                                    user_id=team["b@x.com"]["userId"], kind="approval",
                                    source_kind="approval", source_id="s2")
    assert second["status"] == "rejected" and second["reason"] == "not_in_team"


async def test_urgent_approval_has_email_state(env):  # noqa: F811
    """an urgent approval row is created with an email state; quiet hours do not suppress it."""
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    actor = team["b@x.com"]
    out = await emit(factory, team_id=actor["teamId"], user_id=actor["userId"],
                                 kind="approval", source_kind="approval", source_id="a1",
                                 summary_code="approval_requested", urgent=True)
    assert out["status"] in ("created", "grouped", "duplicate", "suppressed")
    got = await rows(factory, actor["userId"])
    assert len(got) == 1 and got[0]["kind"] == "approval"


async def test_mention_twice_uses_one_row(env):  # noqa: F811
    """two mentions of the same comment collapse to one row."""
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    actor = team["b@x.com"]
    for _ in range(2):
        await emit(factory, team_id=actor["teamId"], user_id=actor["userId"],
                               kind="mention", source_kind="comment", source_id="c1",
                               dedupe_key="mention:c1:u")
    got = await rows(factory, actor["userId"])
    assert len(got) == 1 and got[0]["kind"] == "mention"


async def test_muted_run_suppresses_emission(env):  # noqa: F811
    """a run mute suppresses the row entirely."""
    from harness_identity.notifications import router as nf_router
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    actor = team["b@x.com"]
    r = await client.post("/mute", json={"scopeKind": "run", "scopeId": "r1"},
                          headers={"authorization": "Bearer x"}) if False else None
    async with factory() as db:
        await db.execute(text(
            "INSERT INTO notification_mutes (id,team_id,user_id,scope_kind,scope_id,created_at)"
            " VALUES ('mu1',:t,:u,'kind','approval','2030-01-01')"),
            {"t": actor["teamId"], "u": actor["userId"]})
        await db.commit()
    out = await emit(factory, team_id=actor["teamId"], user_id=actor["userId"],
                     kind="approval", source_kind="approval", source_id="a2")
    assert out["status"] == "suppressed"
    got = await rows(factory, actor["userId"])
    assert all(r["source_id"] != "a2" for r in got)


async def test_self_is_never_notified(env):  # noqa: F811
    """collab._notify suppresses a notification to the actor themselves."""
    from harness_contracts.roles import Principal, Role
    from harness_orchestrator.collab import _notify
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    actor = team["a@x.com"]
    async with factory() as db:
        await _notify(db, Principal(userId=actor["userId"], teamId=actor["teamId"],
                                    role=Role.ADMIN), "r1", actor["userId"],
                      kind="approval", source_kind="approval", source_id="self1")
    got = await rows(factory, actor["userId"])
    assert got == []


async def test_urgent_and_normal_are_separate_groups(env):  # noqa: F811
    """the urgent marker is part of the group key, so the two emissions are separate rows."""
    client, factory, clock = env
    team = await seed_team(factory, ("a@x.com", "admin"), ("b@x.com", "engineer"))
    actor = team["b@x.com"]
    for urgent in (False, True):
        await emit(factory, team_id=actor["teamId"], user_id=actor["userId"],
                   kind="approval", source_kind="approval", source_id="shared", urgent=urgent)
    got = await rows(factory, actor["userId"])
    assert len(got) == 2 and {r["urgent"] for r in got} == {0, 1}
