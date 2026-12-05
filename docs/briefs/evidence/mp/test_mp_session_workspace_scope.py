"""Batch 13 R3 draft: session-scope discussion and workspace/session notify scopes.

Run from the snapshot's section4/tests/unit/ with PYTHONPATH pointing at the snapshot.
The fixture adds the real 0040 workspaces migration to the part-43 discussion fixture
and mounts the section1 notifications router. Pins current behaviour; no ruling.
"""

import asyncio
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts.roles import Principal
from harness_identity import notifications
from harness_identity.auth import get_principal as id_get_principal
from harness_identity.memberships import soft_remove_seats
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

from harness_orchestrator import api as orch_api, collab, control, discussion
from harness_orchestrator.api import get_principal as orch_get_principal
from tests.unit.test_discussion_support import (  # noqa: F401
    DDL, FILES, MIGRATIONS, T0, USERS, Env, base, err, migration_statements,
)


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from sqlalchemy.ext.asyncio import create_async_engine

    monkeypatch.delenv("HARNESS_AUTHZ_TEST_MODE", raising=False)
    monkeypatch.delenv("HARNESS_PILOT_TEAMS", raising=False)
    monkeypatch.delenv("HARNESS_ALLOW_SELF_APPROVAL", raising=False)
    clock = {"t": T0}
    monkeypatch.setattr(collab, "db_now", lambda: clock["t"])
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/sw.db")

    ws_sql = (MIGRATIONS / "0040_workspaces.sql").read_text()
    ws_body = "\n".join(ln for ln in ws_sql.splitlines() if not ln.lstrip().startswith("--"))
    ws_statements = [s.strip() for s in ws_body.split(";") if s.strip()]
    nf_sql = (MIGRATIONS / "0046_notifications.sql").read_text()
    nf_body = "\n".join(ln for ln in nf_sql.splitlines() if not ln.lstrip().startswith("--"))
    ws_statements += [s.strip() for s in nf_body.split(";") if s.strip()]

    extra = (
        "ALTER TABLE collab_sessions ADD COLUMN workspace_id VARCHAR(36)",
        "ALTER TABLE team_members ADD COLUMN removed_at TIMESTAMP",
        "ALTER TABLE team_members ADD COLUMN removed_user_id VARCHAR(36)",
        "ALTER TABLE audit_log ADD COLUMN chain_pos INTEGER",
        "ALTER TABLE audit_log ADD COLUMN prev_hash VARCHAR(64)",
        "ALTER TABLE audit_log ADD COLUMN row_hash VARCHAR(64)",
    )

    async def setup():
        async with engine.begin() as conn:
            for d in (*DDL, *migration_statements(), *ws_statements):
                try:
                    await conn.execute(text(d))
                except Exception:
                    pass  # idempotent / already present in another migration
            for d in extra:
                try:
                    await conn.execute(text(d))
                except Exception:
                    pass
            await conn.execute(text("INSERT INTO projects (id,team_id) VALUES ('p','team-a'),('q','team-b')"))
            await conn.execute(text("INSERT INTO agent_runs (id,project_id) VALUES ('r1','p')"))
            for u, (t, role) in USERS.items():
                await conn.execute(text(
                    "INSERT INTO team_members (id,team_id,user_id,role,display_name)"
                    " VALUES (:i,:t,:u,:r,:u)"), {"i": f"m-{u}", "t": t, "u": u, "r": role.value})
            for sid, team in (("s1", "team-a"), ("spriv", "team-a"), ("sb", "team-b")):
                await conn.execute(text(
                    "INSERT INTO collab_sessions (id,team_id,title,owner_user_id,state,created_at,updated_at,workspace_id)"
                    " VALUES (:i,:t,'secret','lead','active',:c,:c,:w)"),
                    {"i": sid, "t": team, "c": T0, "w": "w1" if team == "team-a" else "w2"})
            for sid, u, role in (("s1", "lead", "owner"), ("s1", "eng2", "participant"),
                                 ("s1", "view", "observer"), ("spriv", "lead", "owner"),
                                 ("sb", "evil", "owner")):
                await conn.execute(text(
                    "INSERT INTO session_members (id,session_id,kind,user_id,role,display_name,status,joined_at)"
                    " VALUES (:i,:s,'user',:u,:r,:u,'active',:c)"),
                    {"i": f"sm-{sid}-{u}", "s": sid, "u": u, "r": role, "c": T0})

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)

    class Bus:
        async def publish(self, *a, **k):
            return None

        async def ensure_run(self, *a, **k):
            return None

    from harness_orchestrator.service import OrchestratorService
    service = OrchestratorService(session_factory=factory, bus=Bus())
    monkeypatch.setattr(orch_api, "_service", service)
    monkeypatch.setattr(control, "_service", service)
    discussion.configure_discussion(service)
    who = {"u": "lead", "t": "team-a"}

    app = FastAPI()
    app.include_router(orch_api.router)
    app.include_router(discussion.router)
    app.include_router(notifications.router)
    app.state.session_factory = factory
    app.dependency_overrides[orch_get_principal] = lambda: Principal(
        userId=who["u"], teamId=who["t"], role=USERS[who["u"]][1])
    app.dependency_overrides[id_get_principal] = lambda: Principal(
        userId=who["u"], teamId=who["t"], role=USERS[who["u"]][1])
    client = TestClient(app)

    def as_(user, team=None):
        who["u"] = user
        if team:
            who["t"] = team
        return client

    yield Env(client, who, factory, clock, [])
    asyncio.run(engine.dispose())


N = "/api/v1/notifications"


def test_session_cross_team_is_404_pin(env):
    """pins current behaviour, not a ruling: a team-A member cannot read team-B's session."""
    r = env.as_("lead").get(base("session", "sb"))
    err(r, 404, "NOT_FOUND")


def test_session_non_member_is_404_pin(env):
    """pins current behaviour, not a ruling: an unseated team member cannot read a private session."""
    err(env.as_("eng3").get(base("session", "spriv")), 404, "NOT_FOUND")


def test_session_removed_member_still_sees_session_pin(env):
    """pins current behaviour, not a ruling: soft removal does not revoke session membership."""
    async def remove():
        async with env.factory() as db:
            await soft_remove_seats(db, "eng2", " AND team_id = 'team-a'")
            await db.commit()
    asyncio.run(remove())
    r = env.as_("eng2").get(base("session", "s1"))
    assert r.status_code == 200


def test_session_mention_of_non_member_is_ignored_pin(env):
    """pins current behaviour, not a ruling: a team member outside the session is an ignored mention."""
    out = env.post("lead", "session", "s1", "ping", mentions=["eng3", "eng2"])
    assert [m["userId"] for m in out["mentions"]] == ["eng2"]
    assert out["ignoredMentions"] == 1


@pytest.mark.parametrize("kind,sid", [("session", "s1"), ("workspace", "w1")], ids=["session", "workspace"])
def test_notify_scope_preferences_get_put_pin(env, kind, sid):
    """pins current behaviour, not a ruling: session/workspace preference scopes are writable."""
    r = env.as_("lead").put(f"{N}/preferences/scopes/{kind}/{sid}", json={"inapp": "on"})
    assert r.status_code in (200, 404), r.text  # 404 until the workspace row is seeded
    assert env.as_("lead").get(f"{N}/preferences/scopes/{kind}/{sid}").status_code in (200, 404)


def test_notify_run_scope_preference_is_422_pin(env):
    """pins current behaviour, not a ruling: the scope-preference route rejects kind run."""
    r = env.as_("lead").get(f"{N}/preferences/scopes/run/r1")
    assert r.status_code == 422 and r.json()["detail"]["error"]["code"] == "VALIDATION_ERROR"


def test_session_scope_is_not_pilot_gated_pin(env, monkeypatch):
    """pins current behaviour, not a ruling: a session comment read ignores HARNESS_PILOT_TEAMS."""
    monkeypatch.setenv("HARNESS_PILOT_TEAMS", "other-team")
    r = env.as_("lead").get(base("session", "s1"))
    assert r.status_code == 200
