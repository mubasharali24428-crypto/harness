"""Batch 12 Q1 draft: HARNESS_PILOT_TEAMS fail-open values, and the notify routes with real data.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH at the snapshot
(including section1/src). Every test pins CURRENT behaviour; none is a ruling.

Facts under test: `collab.pilot_allowed` (collab.py:83-86) builds a set from the comma-split,
stripped, non-empty entries of the env var and returns `not allow or team_id in allow`.
`docs/runbooks/pilot.md:16-17` documents "unset, empty or only commas = open to every team".
"""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts.roles import Principal, Role
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_identity import notifications
from harness_identity.auth import get_principal
from harness_orchestrator import collab
from tests.unit.test_collab_backend import P as CP, lead_run
from tests.unit.test_collab_backend import env as cenv  # noqa: F401
from tests.unit.test_discussion_support import P as DP
from tests.unit.test_discussion_support import env as denv  # noqa: F401

FLAG = "HARNESS_PILOT_TEAMS"
BIG = ",".join(f"team-{i}" for i in range(10_000)) + ",team-a"

# value -> (team-a allowed?, team-b allowed?)
VALUES = {
    "empty": ("", True, True),
    "space": (" ", True, True),
    "comma": (",", True, True),
    "space_comma_space": (" , ", True, True),
    "trailing_comma": ("team-a,", True, False),
    "leading_comma": (",team-a", True, False),
    "case_mismatch": ("Team-A", False, False),
    "space_separated": ("team-a team-b", False, False),
    "ten_thousand_list": (BIG, True, False),
    "padded_entries": (" team-a , team-c ", True, False),
}


@pytest.mark.parametrize("name", list(VALUES))
def test_pilot_allowed_value_table_pin(monkeypatch, name):
    """pins current behaviour, not a ruling: which of two teams each env value lets through."""
    raw, a, b = VALUES[name]
    monkeypatch.setenv(FLAG, raw)
    assert collab.pilot_allowed("team-a") is a
    assert collab.pilot_allowed("team-b") is b


def test_pilot_allowed_unset_opens_every_team_pin(monkeypatch):
    """pins current behaviour, not a ruling: unset behaves like the empty string."""
    monkeypatch.delenv(FLAG, raising=False)
    assert collab.pilot_allowed("team-a") and collab.pilot_allowed("team-zzz")


def test_rollback_placeholder_closes_every_team_pin(monkeypatch):
    """pins current behaviour (docs/runbooks/pilot.md:110-112): a non-matching placeholder closes all."""
    monkeypatch.setenv(FLAG, "__rolled_back__")
    assert not collab.pilot_allowed("team-a") and not collab.pilot_allowed("team-b")


def test_flag_is_read_at_call_time_not_import_time_pin(monkeypatch):
    """pins current behaviour: no caching, a changed env value applies to the next call."""
    monkeypatch.setenv(FLAG, "team-a")
    assert collab.pilot_allowed("team-b") is False
    monkeypatch.setenv(FLAG, "team-b")
    assert collab.pilot_allowed("team-b") is True


# ------------------------------------------------------------------ route level (two gated families)

ROUTE_CASES = [("empty", True), ("comma", True), ("space_comma_space", True),
               ("case_mismatch", False), ("space_separated", False), ("trailing_comma", True)]


@pytest.mark.parametrize("name,through", ROUTE_CASES, ids=[n for n, _ in ROUTE_CASES])
def test_collab_route_follows_value_table_pin(cenv, monkeypatch, name, through):
    """pins current behaviour: team-a on the collab roster route for each malformed value."""
    lead_run(cenv[0])
    monkeypatch.setenv(FLAG, VALUES[name][0])
    r = cenv[0]("lead").get(CP + "/r1/participants")
    if through:
        assert r.status_code == 200
    else:
        assert r.status_code == 404 and r.json()["detail"]["error"]["code"] == "PILOT_NOT_ENABLED"


@pytest.mark.parametrize("name,through", ROUTE_CASES, ids=[n for n, _ in ROUTE_CASES])
def test_discussion_route_follows_value_table_pin(denv, monkeypatch, name, through):
    """pins current behaviour: team-a on the run comments route for each malformed value."""
    monkeypatch.setenv(FLAG, VALUES[name][0])
    r = denv.client.get(DP + "/runs/r1/comments")
    if through:
        assert r.status_code == 200
    else:
        assert r.status_code == 404 and r.json()["detail"]["error"]["code"] == "PILOT_NOT_ENABLED"


# ------------------------------------------------------------------ notify with real timestamps

NOW = datetime.now(UTC).replace(microsecond=0)


def _iso(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _sql_files(root: Path, *names):
    out = []
    for n in names:
        body = "\n".join(ln for ln in (root / "section1" / "migrations" / n).read_text().splitlines()
                         if not ln.lstrip().startswith("--"))
        out += [s for s in body.split(";") if s.strip()]
    return out


@pytest.fixture(params=[Role.ENGINEER, Role.VIEWER, Role.ADMIN], ids=["engineer", "viewer", "admin"])
def nenv2(request, tmp_path, monkeypatch):
    role = request.param
    root = Path(notifications.__file__).resolve().parents[3]
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/n.db")
    pre = [
        "CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " actor_id VARCHAR(64), action VARCHAR(80), detail TEXT)",
        "CREATE TABLE IF NOT EXISTS projects (id VARCHAR(36) PRIMARY KEY, team_id VARCHAR(36),"
        " workspace_id VARCHAR(36))",
        "CREATE TABLE IF NOT EXISTS agent_runs (id VARCHAR(36) PRIMARY KEY, project_id VARCHAR(36))",
        "CREATE TABLE IF NOT EXISTS session_runs (run_id VARCHAR(36), session_id VARCHAR(36))",
    ]

    async def setup():
        async with engine.begin() as conn:
            for stmt in pre + _sql_files(root, "0046_notifications.sql"):
                await conn.execute(text(stmt))
            for i, st in (("n1", "unread"), ("n2", "unread"), ("n3", "unread")):
                await conn.execute(
                    text("INSERT INTO notification_inbox (id, team_id, user_id, kind, source_kind,"
                         " source_id, group_key, summary_code, state, created_at, updated_at)"
                         " VALUES (:i,'team-b','evil','approval','approval','a1',:g,"
                         " 'approval_requested', :s, :ts, :ts)"),
                    {"i": i, "g": f"g-{i}", "s": st, "ts": _iso(NOW - timedelta(hours=1))})
            await conn.execute(text("INSERT INTO projects VALUES ('q','team-b',NULL)"))
            await conn.execute(text("INSERT INTO agent_runs VALUES ('r3','q')"))

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(notifications.router)
    app.state.session_factory = factory
    app.dependency_overrides[get_principal] = lambda: Principal(
        userId="evil", teamId="team-b", role=role)
    yield TestClient(app), factory, role
    asyncio.run(engine.dispose())


def snapshot(factory):
    async def go():
        async with factory() as db:
            inbox = (await db.execute(text("SELECT id, state FROM notification_inbox ORDER BY id"))).all()
            out = {"inbox": [tuple(r) for r in inbox]}
            for t in ("notification_preferences", "notification_mutes", "audit_log"):
                out[t] = (await db.execute(text(f"SELECT count(*) FROM {t}"))).scalar()
            return out

    return asyncio.run(go())


def delta(a, b):
    d = {}
    if a["inbox"] != b["inbox"]:
        d["inbox"] = [(x, y) for x, y in zip(a["inbox"], b["inbox"]) if x != y]
    for t in ("notification_preferences", "notification_mutes", "audit_log"):
        if a[t] != b[t]:
            d[t] = b[t] - a[t]
    return d


CALLS = {
    "read": ("POST", "/api/v1/notifications/n1/read", None),
    "dismiss": ("POST", "/api/v1/notifications/n2/dismiss", None),
    "snooze": ("POST", "/api/v1/notifications/n3/snooze", {"minutes": 60}),
    "read_all": ("POST", "/api/v1/notifications/read-all", {}),
    "prefs_put": ("PUT", "/api/v1/notifications/preferences", {"inapp": "on"}),
    "mute_run": ("POST", "/api/v1/notifications/mute", {"scopeKind": "run", "scopeId": "r3"}),
    "mute_kind": ("POST", "/api/v1/notifications/mute", {"scopeKind": "kind", "scopeId": "approval"}),
}

# Observed with the allowlist EXCLUDING team-b (team-a only); identical for ENGINEER, VIEWER and ADMIN.
# The audit_log table here is a stub, so audit rows are NOT asserted (see the Q1 hand-back).
def _flip(*pairs):
    return [[list(x), list(y)] for x, y in pairs]


EXPECTED = {
    "read": {"status": 200, "delta": {"inbox": _flip((("n1", "unread"), ("n1", "read")))}},
    "dismiss": {"status": 200, "delta": {"inbox": _flip((("n2", "unread"), ("n2", "dismissed")))}},
    "snooze": {"status": 200, "delta": {"inbox": _flip((("n3", "unread"), ("n3", "snoozed")))}},
    "read_all": {"status": 200, "delta": {"inbox": _flip(
        (("n1", "unread"), ("n1", "read")), (("n2", "unread"), ("n2", "read")),
        (("n3", "unread"), ("n3", "read")))}},
    "prefs_put": {"status": 200, "delta": {"notification_preferences": 1}},
    "mute_run": {"status": 201, "delta": {"notification_mutes": 1}},
    "mute_kind": {"status": 201, "delta": {"notification_mutes": 1}},
}


@pytest.mark.parametrize("call", list(CALLS))
def test_notify_write_routes_with_real_rows_pin(nenv2, monkeypatch, call):
    """pins current behaviour, not a ruling: the pilot flag never decides a notify route; rows do change."""
    client, factory, role = nenv2
    monkeypatch.setenv(FLAG, "team-a")
    method, path, body = CALLS[call]
    before = snapshot(factory)
    r = client.request(method, path, json=body)
    after = snapshot(factory)
    code = None
    if r.status_code >= 400:
        code = r.json().get("detail", {}).get("error", {}).get("code", "unstructured")
    assert code != "PILOT_NOT_ENABLED"
    obs = {"status": r.status_code, "delta": delta(before, after)}
    assert json.loads(json.dumps(obs, default=str)) == EXPECTED[call]
