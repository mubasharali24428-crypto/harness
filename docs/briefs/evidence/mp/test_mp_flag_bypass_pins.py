"""Batch 11 P1 draft: pin current behaviour of HARNESS_PILOT_TEAMS bypass routes.

Every test named *_pin pins current behaviour, not a ruling. An allowlist that excludes
team B is set for every call; team B's own run is r3 in the part-41 fixture.
Run from the snapshot's section4/tests/unit/ with PYTHONPATH pointing at the snapshot
(section1/src included for the notify app).
"""

import asyncio
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts.roles import Principal, Role
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_identity import notifications
from harness_identity.auth import get_principal
from tests.unit.test_presence_support import P as FP, env as fenv  # noqa: F401

FLAG = "HARNESS_PILOT_TEAMS"
EXCLUDE_B = "team-a,other-team"

PRESENCE_ROUTES = [
    ("observe", "POST", FP + "/runs/r3/participation/observe", None),
    ("participate", "POST", FP + "/runs/r3/participation/participate", None),
    ("leave", "POST", FP + "/runs/r3/participation/leave", None),
    ("rejoin", "POST", FP + "/runs/r3/participation/rejoin", None),
    ("prefs_get", "GET", FP + "/runs/r3/participation/prefs", None),
    ("prefs_put", "PUT", FP + "/runs/r3/participation/prefs", {"muted": True}),
    ("mute", "POST", FP + "/runs/r3/participation/mute", None),
    ("unmute", "POST", FP + "/runs/r3/participation/unmute", None),
    ("presence_get", "GET", FP + "/runs/r3/presence", None),
    ("heartbeat", "POST", FP + "/runs/r3/presence/heartbeat", {"deviceId": "d1", "state": "online"}),
    ("presence_leave", "POST", FP + "/runs/r3/presence/leave", None),
    ("settings_get", "GET", FP + "/presence-settings", None),
    ("settings_put", "PUT", FP + "/presence-settings", {"mode": "off"}),
]


def counts(factory, tables, where=None):
    out = {}
    for t in tables:
        sql = f"SELECT count(*) FROM {t}" + (f" WHERE {where}" if where else "")
        out[t] = asyncio.run(_count(factory, sql))
    return out


async def _count(factory, sql):
    async with factory() as db:
        return (await db.execute(text(sql))).scalar()


# Observed on the pinned snapshot with the excluding allowlist; tuple = (status, row deltas).
EXPECTED_PRESENCE = {
    "observe": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                      "team_presence_settings": 0, "audit_log": 1}),
    "participate": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                          "team_presence_settings": 0, "audit_log": 0}),
    "leave": (200, {"run_participants": -1, "presence_records": 0, "participant_prefs": 0,
                    "team_presence_settings": 0, "audit_log": 1}),
    "rejoin": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                     "team_presence_settings": 0, "audit_log": 0}),
    "prefs_get": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                        "team_presence_settings": 0, "audit_log": 0}),
    "prefs_put": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 1,
                        "team_presence_settings": 0, "audit_log": 1}),
    "mute": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 1,
                   "team_presence_settings": 0, "audit_log": 1}),
    "unmute": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                     "team_presence_settings": 0, "audit_log": 0}),
    "presence_get": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                           "team_presence_settings": 0, "audit_log": 0}),
    "heartbeat": (200, {"run_participants": 0, "presence_records": 1, "participant_prefs": 0,
                        "team_presence_settings": 0, "audit_log": 0}),
    "presence_leave": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                             "team_presence_settings": 0, "audit_log": 0}),
    "settings_get": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                           "team_presence_settings": 0, "audit_log": 0}),
    "settings_put": (200, {"run_participants": 0, "presence_records": 0, "participant_prefs": 0,
                           "team_presence_settings": 1, "audit_log": 1}),
}

ZERO_NOTIFY = {"notification_inbox": 0, "notification_preferences": 0,
               "notification_mutes": 0, "audit_log": 0}
EXPECTED_NOTIFY = {
    "inbox": (200, ZERO_NOTIFY), "unread_count": (200, ZERO_NOTIFY),
    "read_all": (200, ZERO_NOTIFY), "read": (200, ZERO_NOTIFY),
    "dismiss": (200, ZERO_NOTIFY), "snooze": (200, ZERO_NOTIFY),
    "link": (200, ZERO_NOTIFY), "prefs_get": (200, ZERO_NOTIFY),
    "scope_get": (422, ZERO_NOTIFY), "scope_put": (422, ZERO_NOTIFY),
    "mute": (404, ZERO_NOTIFY), "unmute": (404, ZERO_NOTIFY),
    "unsubscribe": (404, ZERO_NOTIFY),
    "prefs_put": (200, {**ZERO_NOTIFY, "notification_preferences": 1}),
}


def status_and_code(r):
    code = None
    if r.status_code >= 400:
        try:
            code = r.json()["detail"]["error"]["code"]
        except Exception:
            code = "unstructured"
    return r.status_code, code


@pytest.fixture()
def team_b_run(fenv, monkeypatch):
    fenv.seat("r3", "evil", "participant")
    monkeypatch.setenv(FLAG, EXCLUDE_B)
    return fenv


@pytest.mark.parametrize("name,method,path,body", PRESENCE_ROUTES, ids=[r[0] for r in PRESENCE_ROUTES])
def test_presence_family_on_own_team_with_excluding_allowlist_pin(team_b_run, name, method, path, body):
    """pins current behaviour, not a ruling: the team-B route is not PILOT_NOT_ENABLED."""
    before = counts(team_b_run.factory,
                    ["run_participants", "presence_records", "participant_prefs",
                     "team_presence_settings", "audit_log"])
    r = team_b_run.as_("evil").request(method, path, json=body)
    st, code = status_and_code(r)
    assert code != "PILOT_NOT_ENABLED"
    after = counts(team_b_run.factory,
                   ["run_participants", "presence_records", "participant_prefs",
                    "team_presence_settings", "audit_log"])
    expected_status, expected_delta = EXPECTED_PRESENCE[name]
    assert st == expected_status
    assert {k: after[k] - before[k] for k in before} == expected_delta


@pytest.mark.parametrize("name,method,path,body", PRESENCE_ROUTES, ids=[r[0] for r in PRESENCE_ROUTES])
def test_presence_family_cross_team_stays_404_pin(fenv, monkeypatch, name, method, path, body):
    """pins current behaviour, not a ruling: a team-B member on team-A's run gets 404."""
    monkeypatch.setenv(FLAG, EXCLUDE_B)
    target = path.replace("/runs/r3/", "/runs/r1/")
    r = fenv.as_("evil").request(method, target, json=body)
    st, code = status_and_code(r)
    # presence-settings is team-scoped, not run-scoped: no cross-team case exists for it.
    if "presence-settings" in target:
        assert st in (200, 403)
    else:
        assert (st, code) == (404, "NOT_FOUND")


# ------------------------------------------------------------------ notify (section1 app)


@pytest.fixture()
def nenv(monkeypatch, tmp_path):  # noqa: F811
    mig = Path(notifications.__file__).resolve().parents[3] / "section1" / "migrations" / "0046_notifications.sql"
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/n.db")
    body = "\n".join(ln for ln in mig.read_text().splitlines() if not ln.lstrip().startswith("--"))
    ddl = [
        "CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT," +
        " actor_id VARCHAR(64), action VARCHAR(80), detail TEXT)",
        "CREATE TABLE IF NOT EXISTS projects (id VARCHAR(36) PRIMARY KEY, team_id VARCHAR(36),"
        " workspace_id VARCHAR(36))",
        "CREATE TABLE IF NOT EXISTS agent_runs (id VARCHAR(36) PRIMARY KEY, project_id VARCHAR(36))",
    ]

    async def setup():
        async with engine.begin() as conn:
            for stmt in ddl + [s for s in body.split(";") if s.strip()]:
                await conn.execute(text(stmt))
            await conn.execute(text(
                "INSERT INTO notification_inbox (id, team_id, user_id, kind, source_kind,"
                " source_id, group_key, summary_code, created_at, updated_at)"
                " VALUES ('n1','team-b','evil','approval','approval','a1','g1',"
                " 'approval_requested','2030-01-01 12:00:00','2030-01-01 12:00:00')"))
            await conn.execute(text("INSERT INTO projects VALUES ('p','team-a',NULL), ('q','team-b',NULL)"))
            await conn.execute(text("INSERT INTO agent_runs VALUES ('r1','p'), ('r3','q')"))

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(notifications.router)
    app.state.session_factory = factory
    app.dependency_overrides[get_principal] = lambda: Principal(
        userId="evil", teamId="team-b", role=Role.ENGINEER)
    yield TestClient(app), factory
    asyncio.run(engine.dispose())


NOTIFY_ROUTES = [
    ("inbox", "GET", "/api/v1/notifications", None),
    ("unread_count", "GET", "/api/v1/notifications/unread-count", None),
    ("read_all", "POST", "/api/v1/notifications/read-all", {}),
    ("read", "POST", "/api/v1/notifications/n1/read", None),
    ("dismiss", "POST", "/api/v1/notifications/n1/dismiss", None),
    ("snooze", "POST", "/api/v1/notifications/n1/snooze", {"minutes": 60}),
    ("link", "GET", "/api/v1/notifications/link/n1", None),
    ("prefs_get", "GET", "/api/v1/notifications/preferences", None),
    ("prefs_put", "PUT", "/api/v1/notifications/preferences", {"inapp": "on"}),
    ("scope_get", "GET", "/api/v1/notifications/preferences/scopes/run/r1", None),
    ("scope_put", "PUT", "/api/v1/notifications/preferences/scopes/run/r1", {"inapp": "on"}),
    ("mute", "POST", "/api/v1/notifications/mute", {"scopeKind": "run", "scopeId": "r1"}),
    ("unmute", "DELETE", "/api/v1/notifications/mute/missing", None),
    ("unsubscribe", "POST", "/api/v1/notifications/unsubscribe", {"token": "x" * 20}),
]


@pytest.mark.parametrize("name,method,path,body", NOTIFY_ROUTES, ids=[r[0] for r in NOTIFY_ROUTES])
def test_notify_family_on_own_team_with_excluding_allowlist_pin(nenv, monkeypatch, name, method, path, body):
    """pins current behaviour, not a ruling: no notify route checks the pilot allowlist."""
    client, factory = nenv
    monkeypatch.setenv(FLAG, EXCLUDE_B)
    before = counts(factory, ["notification_inbox", "notification_preferences",
                              "notification_mutes", "audit_log"])
    r = client.request(method, path, json=body)
    st, code = status_and_code(r)
    assert code != "PILOT_NOT_ENABLED"
    after = counts(factory, ["notification_inbox", "notification_preferences",
                             "notification_mutes", "audit_log"])
    expected_status, expected_delta = EXPECTED_NOTIFY[name]
    assert st == expected_status
    assert {k: after[k] - before[k] for k in before} == expected_delta
