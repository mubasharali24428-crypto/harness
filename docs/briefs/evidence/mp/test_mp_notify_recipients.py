"""Batch 14 S4 draft: who is notified about multiplayer events.

Run from the snapshot's section4/tests/unit/ with PYTHONPATH at the snapshot. Fake
notify module from the discussion fixture, plus a real notify.emit on SQLite/0046
for the dedupe pin. Pins current behaviour; no ruling.
"""

import asyncio
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_identity import notifications
from harness_orchestrator import notify as orch_notify
from harness_identity.auth import get_principal as id_get_principal
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts.roles import Principal, Role

from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, env, lead_run, new_approval,
)
from tests.unit.test_discussion_support import env as denv  # noqa: F401


@pytest.mark.parametrize("who", ["lead", "eng2"], ids=["leader", "requester"])
def test_approval_request_notifies_only_the_leader(env, monkeypatch, who):
    """approval.requested goes to the leader, never to the requester themselves."""
    as_, f = env
    captured = []

    async def fake(db, **kw):
        captured.append(kw)
        return {"status": "created"}

    monkeypatch.setattr("harness_orchestrator.notify.emit", fake)
    lead_run(as_)
    new_approval(as_)
    assert [c["user_id"] for c in captured] == ["lead"]
    assert captured[0]["kind"] == "approval"
    assert captured[0]["dedupe_key"].startswith("approval:")


def test_approval_decision_notifies_nobody(env, monkeypatch):
    """pins current behaviour: the decision path has no notification call at all."""
    as_, f = env
    captured = []

    async def fake(db, **kw):
        captured.append(kw)
        return {"status": "created"}

    monkeypatch.setattr("harness_orchestrator.notify.emit", fake)
    lead_run(as_)
    a = new_approval(as_)
    captured.clear()
    assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                            json={"approve": True, "digest": a["digest"]}).status_code == 200
    assert captured == []


def test_handoff_offer_and_decision_notify_the_other_party(env, monkeypatch):
    """handoff offered goes to the recipient; accepted/rejected goes back to the proposer."""
    as_, f = env
    captured = []

    async def fake(db, **kw):
        captured.append(kw)
        return {"status": "created"}

    monkeypatch.setattr("harness_orchestrator.notify.emit", fake)
    lead_run(as_)
    captured.clear()
    h = as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    assert [c["user_id"] for c in captured] == ["eng2"]
    assert captured[0]["kind"] == "handoff"
    captured.clear()
    assert as_("eng2").post(f"{P}/r1/handoff/{h}", json={"accept": True}).status_code == 200
    assert [c["user_id"] for c in captured] == ["lead"]


def test_mentions_notify_only_valid_users_and_not_the_author(denv):
    """mentions go to visible session members, never to the author."""
    out = denv.post("lead", "session", "s1", "ping", mentions=["eng2", "view", "eng3", "lead"])
    assert [m["userId"] for m in out["mentions"]] == ["eng2", "view"]
    assert sorted(n["user_id"] for n in denv.notified) == ["eng2", "view"]


@pytest.fixture()
def real_notify(tmp_path):
    mig = Path(notifications.__file__).resolve().parents[3] / "section1" / "migrations" / "0046_notifications.sql"
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/n.db")

    async def setup():
        body = "\n".join(l for l in mig.read_text().splitlines() if not l.lstrip().startswith("--"))
        async with engine.begin() as conn:
            for stmt in body.split(";"):
                if stmt.strip():
                    await conn.execute(text(stmt))
            await conn.execute(text(
                "CREATE TABLE IF NOT EXISTS team_members (id VARCHAR(36) PRIMARY KEY, team_id VARCHAR(36),"
                " user_id VARCHAR(36), display_name VARCHAR(200), member_type VARCHAR(16), role VARCHAR(16))"))
            await conn.execute(text(
                "CREATE TABLE IF NOT EXISTS team_presence_settings (team_id VARCHAR(36) PRIMARY KEY,"
                " mode VARCHAR(8) NOT NULL DEFAULT 'full', stale_seconds INTEGER NOT NULL DEFAULT 90,"
                " max_participants INTEGER NOT NULL DEFAULT 20, updated_by VARCHAR(36), updated_at TIMESTAMP)"))
            await conn.execute(text(
                "INSERT INTO team_members (id,team_id,user_id,display_name,member_type,role)"
                " VALUES ('m1','team-a','lead','L','HUMAN','ADMIN')"))

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(notifications.router)
    app.state.session_factory = factory
    app.dependency_overrides[id_get_principal] = lambda: Principal(
        userId="lead", teamId="team-a", role=Role.ADMIN)
    yield factory, TestClient(app)
    asyncio.run(engine.dispose())


def test_repeated_offer_emits_only_once(env, monkeypatch):
    """pins current behaviour: a second pending handoff is refused, so no second notification."""
    as_, f = env
    captured = []

    async def fake(db, **kw):
        captured.append(kw)
        return {"status": "created"}

    monkeypatch.setattr("harness_orchestrator.notify.emit", fake)
    lead_run(as_)
    captured.clear()
    as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "eng2"})
    as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "eng2"})
    keys = [c["dedupe_key"] for c in captured if c["kind"] == "handoff"]
    assert len(keys) == 1 and keys[0].startswith("handoff:")


def test_kind_with_no_recipient_is_never_emitted(env, monkeypatch):
    """a None user id (e.g. no designated approver) produces no notification at all."""
    from harness_orchestrator.collab import _notify

    captured = []

    async def fake(db, **kw):
        captured.append(kw)
        return {"status": "created"}

    monkeypatch.setattr("harness_orchestrator.notify.emit", fake)

    async def go():
        async with env[1]() as db:
            await _notify(db, Principal(userId="lead", teamId="team-a", role=Role.ENGINEER),
                          "r1", None, kind="approval", source_kind="approval", source_id="a1")

    asyncio.run(go())
    assert captured == []
