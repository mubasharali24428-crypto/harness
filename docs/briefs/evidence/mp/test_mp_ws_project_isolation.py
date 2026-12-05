"""Batch 13 R4 draft: project-socket cross-team isolation (section1).

Copy to the snapshot's section1/tests/ and run with the section1 venv. Uses the
single-loop MiniWs driver from test_ws_auth.py. Pins current behaviour; no ruling.
"""

import asyncio
import hashlib
import sqlite3
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from harness_identity.eventbus import EventBus, principal_still_valid
from tests.test_ws_auth import DB_DIR, DB_FILE, MiniWs, _expect_reject, _mk, _seed_sync, db  # noqa: F401


def _seed_two_teams():
    _seed_sync()  # u1/t1/proj-1, token goodtok
    later = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    con = sqlite3.connect(DB_FILE)
    con.executescript(f"""
        INSERT OR IGNORE INTO teams (id, name) VALUES ('t2','Team2');
        INSERT OR IGNORE INTO users (id,email,name,is_active) VALUES ('u2','b@x.com','B',1);
        INSERT OR IGNORE INTO users (id,email,name,is_active) VALUES ('u3','c@x.com','C',1);
        INSERT OR IGNORE INTO projects (id,team_id,name) VALUES ('proj-2','t2','other');
        INSERT OR IGNORE INTO team_members (id,team_id,user_id,display_name,member_type,role)
            VALUES ('m2','t2','u2','B','HUMAN','ENGINEER');
        INSERT OR IGNORE INTO auth_sessions (token_hash,user_id,team_id,expires_at)
            VALUES ('{hashlib.sha256(b'goodtok2').hexdigest()}','u2','t2','{later}');
        INSERT OR IGNORE INTO agent_runs (id,project_id,state) VALUES ('r2','proj-2','idle');
    """)
    con.commit()
    con.close()


async def test_team_a_user_cannot_subscribe_to_team_b_project(db):
    """pins current behaviour, not a ruling: a foreign-project upgrade closes 4404."""
    _seed_two_teams()
    app = _mk(db)
    async with MiniWs(app, "/api/v1/ws/proj-2?token=goodtok") as ws:
        _expect_reject(ws, 4404)


async def test_unknown_project_uses_the_same_close_code(db):
    """pins current behaviour, not a ruling: unknown and foreign projects share the 4404 envelope."""
    _seed_two_teams()
    app = _mk(db)
    codes = []
    for target in ("/api/v1/ws/proj-2?token=goodtok", "/api/v1/ws/proj-does-not-exist?token=goodtok"):
        async with MiniWs(app, target) as ws:
            codes.append(ws.close_code)
    assert codes == [4404, 4404]


def test_bus_fanout_is_keyed_only_by_project(db):
    """pins current behaviour, not a ruling: a frame goes to queues of that project only."""
    bus = EventBus(db)
    a = asyncio.run(bus.subscribe("proj-1"))
    b = asyncio.run(bus.subscribe("proj-2"))
    frame = SimpleNamespace(projectId="proj-2", seq=1)
    bus._fanout_local(frame)
    assert b.get_nowait() is frame
    assert a.empty()


async def test_collab_socket_with_foreign_run_closes_4404(db):
    """pins current behaviour, not a ruling: a team-B run on a team-A project is refused."""
    _seed_two_teams()
    app = _mk(db)
    async with MiniWs(app, "/api/v1/ws/proj-1/runs/r2/collab?token=goodtok") as ws:
        _expect_reject(ws, 4404)


def test_project_moved_to_other_team_fails_the_next_recheck(db):
    """pins current behaviour, not a ruling: a moved project is no longer readable by its old team."""
    _seed_two_teams()
    from harness_contracts.roles import Principal, Role
    p = Principal(userId="u1", teamId="t1", role=Role.ADMIN)
    assert asyncio.run(principal_still_valid(db, p, "proj-1")) is True

    async def move():
        async with db() as sess:
            await sess.execute(__import__("sqlalchemy").text(
                "UPDATE projects SET team_id='t2' WHERE id='proj-1'"))
            await sess.commit()

    asyncio.run(move())
    assert asyncio.run(principal_still_valid(db, p, "proj-1")) is False


def test_user_seated_in_two_teams_can_open_both_projects(db):
    """pins current behaviour, not a ruling: each bearer token carries its own team."""
    _seed_two_teams()
    later = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    con = sqlite3.connect(DB_FILE)
    con.executescript(f"""
        INSERT OR IGNORE INTO team_members (id,team_id,user_id,display_name,member_type,role)
            VALUES ('m3a','t1','u3','C','HUMAN','ENGINEER');
        INSERT OR IGNORE INTO team_members (id,team_id,user_id,display_name,member_type,role)
            VALUES ('m3b','t2','u3','C','HUMAN','ENGINEER');
        INSERT OR IGNORE INTO auth_sessions (token_hash,user_id,team_id,expires_at)
            VALUES ('{hashlib.sha256(b'goodtok3a').hexdigest()}','u3','t1','{later}');
        INSERT OR IGNORE INTO auth_sessions (token_hash,user_id,team_id,expires_at)
            VALUES ('{hashlib.sha256(b'goodtok3b').hexdigest()}','u3','t2','{later}');
    """)
    con.commit()
    con.close()
    app = _mk(db)

    async def both():
        async with MiniWs(app, "/api/v1/ws/proj-1?token=goodtok3a") as w1:
            r1 = w1.accepted
        async with MiniWs(app, "/api/v1/ws/proj-2?token=goodtok3b") as w2:
            r2 = w2.accepted
        return r1, r2

    assert asyncio.run(both()) == (True, True)
