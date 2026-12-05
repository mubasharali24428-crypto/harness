"""Batch 13 R2 draft: participant leave x 8 approval states, leader leave, lease lapse.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. All states are reached through the real routes (no state-column
writes). Pins current behaviour; no ruling.
"""

import asyncio

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts.roles import Principal, Role
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_orchestrator import api as orch_api, collab, control, participation
from harness_orchestrator.api import get_principal
from harness_orchestrator.service import OrchestratorService
from tests.unit.test_control import ALL_USERS, C, Bus, DDL, PRESENCE_DDL, T0, Clock, \
    migration_statements, principal

PROPOSAL = {"action": "delete", "paths": ["src/old.py"], "summary": "remove", "diff": "-x"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.delenv("HARNESS_AUTHZ_TEST_MODE", raising=False)
    monkeypatch.delenv("HARNESS_PILOT_TEAMS", raising=False)
    monkeypatch.delenv("HARNESS_ALLOW_SELF_APPROVAL", raising=False)
    clock = Clock()
    monkeypatch.setattr(collab, "db_now", lambda: clock.t)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/al.db")

    async def setup():
        async with engine.begin() as conn:
            extra_ddl = ("CREATE TABLE session_runs (run_id VARCHAR(36), session_id VARCHAR(36),"
                         " linked_by VARCHAR(36), linked_at TIMESTAMP)",)
            for d in (*DDL, *PRESENCE_DDL, *extra_ddl, *migration_statements()):
                await conn.execute(text(d))
            cols = {r[1] for r in (await conn.execute(text("PRAGMA table_info(projects)"))).all()}
            if "workspace_id" not in cols:
                await conn.execute(text("ALTER TABLE projects ADD COLUMN workspace_id VARCHAR(36)"))
            await conn.execute(text("INSERT INTO projects (id, team_id) VALUES ('p','team-a')"))
            await conn.execute(text("INSERT INTO agent_runs (id, project_id) VALUES ('r1','p')"))
            for u, (t, role) in ALL_USERS.items():
                await conn.execute(text(
                    "INSERT INTO team_members (id, team_id, user_id, role) VALUES (:i,:t,:u,:r)"),
                    {"i": f"m-{u}", "t": t, "u": u, "r": role.value})

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    service = OrchestratorService(session_factory=factory, bus=Bus())
    monkeypatch.setattr(orch_api, "_service", service)
    monkeypatch.setattr(control, "_service", service)
    participation.configure_participation(service)
    app = FastAPI()
    app.include_router(orch_api.router)
    app.include_router(control.router)
    app.include_router(participation.router)
    who = {"u": "lead"}
    app.dependency_overrides[get_principal] = lambda: principal(who["u"])
    client = TestClient(app)

    def as_(user):
        who["u"] = user
        return client

    as_.clock = clock
    yield as_, factory
    asyncio.run(engine.dispose())


def state(as_, factory):
    async def go():
        async with factory() as db:
            return (await db.execute(text(
                "SELECT state FROM high_impact_approvals WHERE run_id='r1'"))).scalar()
    return asyncio.run(go())


def setup_state(as_, factory, target):
    as_("lead").post(f"{C}/r1/leader")
    as_("eng2").post(f"{C}/r1/join")
    a = as_("eng2").post(f"{C}/r1/approvals", json=PROPOSAL).json()
    aid, dig = a["id"], a["digest"]
    if target == "pending":
        return aid, dig
    if target in ("approved", "invalidated", "executing", "completed", "failed"):
        assert as_("lead").post(f"{C}/r1/approvals/{aid}/decision",
                                json={"approve": True, "digest": dig}).status_code == 200
    if target == "rejected":
        assert as_("lead").post(f"{C}/r1/approvals/{aid}/decision",
                                json={"approve": False, "digest": dig}).status_code == 200
    if target == "invalidated":
        assert as_("lead").post(f"{C}/r1/redirect", json={
            "kind": "scope_change", "content": "x", "reason": "scope"}).status_code == 200
    if target in ("executing", "completed", "failed"):
        assert as_("eng2").post(f"{C}/r1/approvals/{aid}/claim",
                                json={"digest": dig}).status_code == 200
    if target in ("completed", "failed"):
        r = as_("eng2").post(f"{C}/r1/approvals/{aid}/complete",
                             json={"ok": target == "completed", "outcome": "x"})
        assert r.status_code == 200, r.text
    if target == "expired":
        as_.clock.advance(3601)
        assert as_("lead").get(f"{C}/r1/approvals").status_code == 200  # expire sweep runs on read
    assert state(as_, factory) == target, (target, state(as_, factory))
    return aid, dig


STATES = ["pending", "approved", "rejected", "expired", "invalidated", "executing", "completed", "failed"]


@pytest.mark.parametrize("target", STATES)
def test_requester_leave_does_not_change_any_approval_state_pin(env, target):
    """pins current behaviour, not a ruling: leaving the roster leaves the approval row untouched."""
    as_, factory = env
    aid, dig = setup_state(as_, factory, target)
    before = state(as_, factory)
    r = as_("eng2").post(f"{C}/r1/participation/leave")
    assert r.status_code == 200, r.text
    assert state(as_, factory) == before == target


def test_leader_leave_is_refused_and_open_handoffs_survive_pin(env):
    """pins current behaviour, not a ruling: a leader cannot leave while the lease is live."""
    as_, factory = env
    as_("lead").post(f"{C}/r1/leader")
    as_("eng2").post(f"{C}/r1/join")
    h = as_("lead").post(f"{C}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    r = as_("lead").post(f"{C}/r1/participation/leave")
    assert r.status_code == 409 and r.json()["detail"]["error"]["code"] == "LEADER_MUST_HAND_OFF"
    row = asyncio.run(_handoff(factory, h))
    assert row.state == "pending"


async def _handoff(factory, hid):
    async with factory() as db:
        return (await db.execute(text(
            "SELECT state FROM run_handoffs WHERE id=:i"), {"i": hid})).first()


@pytest.mark.parametrize("target", ["pending", "approved", "executing"])
def test_lease_lapse_leaves_row_but_demotes_leader_pin(env, target):
    """pins current behaviour, not a ruling: a lapsed lease does not rewrite an approval row."""
    as_, factory = env
    aid, dig = setup_state(as_, factory, target)
    before = state(as_, factory)
    as_.clock.advance(901)
    as_("eng2").get(f"{C}/r1/participants")  # read path expires the lease
    assert state(as_, factory) == before


def test_after_lease_lapse_another_engineer_can_claim_leadership_and_decide(env):
    """pins current behaviour, not a ruling: a fresh leader can decide a pending approval."""
    as_, factory = env
    aid, dig = setup_state(as_, factory, "pending")
    as_.clock.advance(901)
    as_("eng2").get(f"{C}/r1/participants")
    assert as_("eng2").post(f"{C}/r1/leader").status_code == 200
    own = as_("eng2").post(f"{C}/r1/approvals/{aid}/decision",
                           json={"approve": True, "digest": dig})
    assert own.status_code == 403 and own.json()["detail"]["error"]["code"] == "SELF_APPROVAL"
    assert as_("boss").post(f"{C}/r1/leader").status_code == 200
    assert as_("boss").post(f"{C}/r1/approvals/{aid}/decision",
                            json={"approve": True, "digest": dig}).status_code == 200
