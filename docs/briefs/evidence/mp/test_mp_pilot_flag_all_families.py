"""Batch 10 N5 draft: HARNESS_PILOT_TEAMS on one representative route of each family.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot (which includes section1/src for the notify app).
Flag rule (collab.py:83-86): a non-empty list that omits the team is the rollback;
unset, empty, whitespace-only or trailing-comma values open the pilot to every team.
An xfail(strict=True) cell means the family does NOT honour the flag on that route;
that is a recorded observation, not a fix or a ruling.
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
from tests.unit.test_collab_backend import P as CP, lead_run
from tests.unit.test_collab_backend import env as cenv  # noqa: F401
from tests.unit.test_discussion_support import P as DP
from tests.unit.test_discussion_support import env as denv  # noqa: F401
from tests.unit.test_presence_support import P as PP, env as penv  # noqa: F401

FLAG = "HARNESS_PILOT_TEAMS"
ON = "team-a"
OFF = "other-team"
OPEN_VALUES = [("on_allowlist", ON), ("unset", None), ("whitespace", "   "), ("trailing_comma", ",")]

xfail_ignored = pytest.mark.xfail(
    strict=True, reason="OBSERVATION: this route family does not consult HARNESS_PILOT_TEAMS"
)


def set_flag(monkeypatch, value):
    if value is None:
        monkeypatch.delenv(FLAG, raising=False)
    else:
        monkeypatch.setenv(FLAG, value)


def code(r):
    if r.status_code == 404:
        return r.json()["detail"]["error"]["code"]
    return None


# ------------------------------------------------------------------ section1 notify app


@pytest.fixture()
def nenv(tmp_path, monkeypatch):  # noqa: F811
    root = Path(notifications.__file__).resolve().parents[3]
    mig = root / "section1" / "migrations" / "0046_notifications.sql"
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/n.db")

    async def setup():
        body = "\n".join(
            ln for ln in mig.read_text().splitlines() if not ln.lstrip().startswith("--")
        )
        async with engine.begin() as conn:
            for stmt in body.split(";"):
                if stmt.strip():
                    await conn.execute(text(stmt))

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    app = FastAPI()
    app.include_router(notifications.router)
    app.state.session_factory = factory
    app.dependency_overrides[get_principal] = lambda: Principal(
        userId="lead", teamId="team-a", role=Role.ENGINEER)
    yield TestClient(app)
    asyncio.run(engine.dispose())


ROUTES = {
    "collab": (CP + "/r1/participants", cenv),
    "participation": (PP + "/runs/r1/participation/prefs", penv),
    "presence": (PP + "/runs/r1/presence", penv),
    "discussion": (DP + "/runs/r1/comments", denv),
    "notify": ("/api/v1/notifications", nenv),
}


def call_family(family, fixture, monkeypatch, value):
    set_flag(monkeypatch, value)
    path = ROUTES[family][0]
    if family == "collab":
        return fixture("lead").get(path)  # collab env yields (as_, factory)
    return fixture.get(path)


@pytest.mark.parametrize("name,value", OPEN_VALUES, ids=[n for n, _ in OPEN_VALUES])
def test_collab_flag_open_cases(cenv, monkeypatch, name, value):
    lead_run(cenv[0])
    r = call_family("collab", cenv[0], monkeypatch, value)
    assert r.status_code == 200 and code(r) != "PILOT_NOT_ENABLED"


@pytest.mark.parametrize("name,value", OPEN_VALUES, ids=[n for n, _ in OPEN_VALUES])
def test_participation_flag_open_cases(penv, monkeypatch, name, value):
    r = call_family("participation", penv.client, monkeypatch, value)
    assert r.status_code == 200 and code(r) != "PILOT_NOT_ENABLED"


@pytest.mark.parametrize("name,value", OPEN_VALUES, ids=[n for n, _ in OPEN_VALUES])
def test_presence_flag_open_cases(penv, monkeypatch, name, value):
    r = call_family("presence", penv.client, monkeypatch, value)
    assert r.status_code == 200 and code(r) != "PILOT_NOT_ENABLED"


@pytest.mark.parametrize("name,value", OPEN_VALUES, ids=[n for n, _ in OPEN_VALUES])
def test_discussion_flag_open_cases(denv, monkeypatch, name, value):
    r = call_family("discussion", denv.client, monkeypatch, value)
    assert r.status_code == 200 and code(r) != "PILOT_NOT_ENABLED"


@pytest.mark.parametrize("name,value", OPEN_VALUES, ids=[n for n, _ in OPEN_VALUES])
def test_notify_flag_open_cases(nenv, monkeypatch, name, value):
    r = call_family("notify", nenv, monkeypatch, value)
    assert r.status_code == 200 and code(r) != "PILOT_NOT_ENABLED"


def test_collab_off_allowlist_is_refused(cenv, monkeypatch):
    lead_run(cenv[0])
    r = call_family("collab", cenv[0], monkeypatch, OFF)
    assert r.status_code == 404 and code(r) == "PILOT_NOT_ENABLED"


def test_discussion_off_allowlist_is_refused(denv, monkeypatch):
    r = call_family("discussion", denv.client, monkeypatch, OFF)
    assert r.status_code == 404 and code(r) == "PILOT_NOT_ENABLED"


@xfail_ignored
def test_participation_off_allowlist_is_refused(penv, monkeypatch):
    r = call_family("participation", penv.client, monkeypatch, OFF)
    assert r.status_code == 404 and code(r) == "PILOT_NOT_ENABLED"


@xfail_ignored
def test_presence_off_allowlist_is_refused(penv, monkeypatch):
    r = call_family("presence", penv.client, monkeypatch, OFF)
    assert r.status_code == 404 and code(r) == "PILOT_NOT_ENABLED"


@xfail_ignored
def test_notify_off_allowlist_is_refused(nenv, monkeypatch):
    r = call_family("notify", nenv, monkeypatch, OFF)
    assert r.status_code == 404 and code(r) == "PILOT_NOT_ENABLED"


# ------------------------------------------------------------------ direct control (negative control target)


def test_pilot_allowed_rule_for_the_four_flag_shapes(monkeypatch):
    from harness_orchestrator import collab

    monkeypatch.setenv(FLAG, ON)
    assert collab.pilot_allowed("team-a") is True
    monkeypatch.setenv(FLAG, OFF)
    assert collab.pilot_allowed("team-a") is False
    for value in (None, "   ", ","):
        set_flag(monkeypatch, value)
        assert collab.pilot_allowed("team-a") is True
