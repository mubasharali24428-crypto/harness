"""M1 draft: denial-audit gaps for the four modules the 2026-10-18 matrix skips.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Uses the part-41 SQLite fixture (real routers, real audit
table); only new audit rows are measured, as in test_collab_denial_audit.py.
Findings stay in the hand-back.
"""

import pytest
from sqlalchemy import text

from harness_orchestrator import participation
from tests.unit.test_presence_support import env as env  # noqa: F401

P = "/api/v1/orchestrator"
PART = P + "/runs/r1/participation"


def check(response, status, code, env_, before, action="authz.denied"):
    # pytest.fail raises Failed, not AssertionError: broken authorization cannot xfail.
    if response.status_code != status:
        pytest.fail(f"Expected {status}, got {response.status_code}: {response.text}")
    if response.json().get("detail", {}).get("error", {}).get("code") != code:
        pytest.fail(f"Expected {code}: {response.text}")
    added = env_.audit()[before:]
    assert added == [action], f"Expected one {action} audit row; got {added}"


def team(env_):
    env_.seat("r1", "lead", "leader")
    env_.seat("r1", "eng2")
    env_.seat("r1", "view", "observer")


PART_CROSS_TEAM = [
    ("observe", "POST", PART + "/observe", None),
    ("participate", "POST", PART + "/participate", None),
    ("leave", "POST", PART + "/leave", None),
    ("rejoin", "POST", PART + "/rejoin", None),
    ("prefs_get", "GET", PART + "/prefs", None),
    ("prefs_put", "PUT", PART + "/prefs", {}),
    ("mute", "POST", PART + "/mute", None),
    ("unmute", "POST", PART + "/unmute", None),
]

PRES_CROSS_TEAM = [
    ("presence", "GET", P + "/runs/r1/presence", None),
    ("heartbeat", "POST", P + "/runs/r1/presence/heartbeat", {"deviceId": "d1", "state": "online"}),
    ("presence_leave", "POST", P + "/runs/r1/presence/leave", None),
]


@pytest.mark.parametrize("case", PART_CROSS_TEAM, ids=[c[0] for c in PART_CROSS_TEAM])
def test_participation_cross_team_404_has_exactly_one_audit(env, case):
    """Invariant: a foreign-team participation call leaves one authz.denied row, not zero."""
    name, method, path, body = case
    team(env)
    before = len(env.audit())
    check(env.as_("evil").request(method, path, json=body), 404, "NOT_FOUND", env, before)


@pytest.mark.parametrize("case", PRES_CROSS_TEAM, ids=[c[0] for c in PRES_CROSS_TEAM])
def test_presence_cross_team_404_has_exactly_one_audit(env, case):
    """Invariant: a foreign-team run-presence call leaves one authz.denied row."""
    name, method, path, body = case
    team(env)
    before = len(env.audit())
    check(env.as_("evil").request(method, path, json=body), 404, "NOT_FOUND", env, before)


@pytest.mark.xfail(strict=True, reason="DEFECT?: observe ROLE_CHANGED race writes no audit row (participation.py:122-123)")
def test_observe_role_changed_race_audit_gap(env, monkeypatch):
    """Invariant: a lost observe race yields one coded refusal and one audit row."""
    team(env)
    real = participation._me

    async def racer(db, run_id, user_id):
        row = await real(db, run_id, user_id)
        if user_id == "eng2":
            await db.execute(
                text("UPDATE run_participants SET role = 'observer' WHERE run_id = :r AND user_id = :u"),
                {"r": run_id, "u": user_id},
            )
            await db.commit()
        return row

    monkeypatch.setattr(participation, "_me", racer)
    before = len(env.audit())
    r = env.as_("eng2").post(PART + "/observe")
    assert r.status_code == 409 and r.json()["detail"]["error"]["code"] == "ROLE_CHANGED"
    assert env.audit()[before:] == ["authz.denied"]


@pytest.mark.xfail(strict=True, reason="DEFECT?: participate ROLE_CHANGED race writes no audit row (participation.py:148-149)")
def test_participate_role_changed_race_audit_gap(env, monkeypatch):
    """Invariant: a lost participate race yields one coded refusal and one audit row."""
    team(env)
    env.as_("eng2").post(PART + "/observe")
    real = participation._me

    async def racer(db, run_id, user_id):
        row = await real(db, run_id, user_id)
        if user_id == "eng2":
            await db.execute(
                text("UPDATE run_participants SET role = 'participant' WHERE run_id = :r AND user_id = :u"),
                {"r": run_id, "u": user_id},
            )
            await db.commit()
        return row

    monkeypatch.setattr(participation, "_me", racer)
    before = len(env.audit())
    r = env.as_("eng2").post(PART + "/participate")
    assert r.status_code == 409 and r.json()["detail"]["error"]["code"] == "ROLE_CHANGED"
    assert env.audit()[before:] == ["authz.denied"]


@pytest.mark.xfail(strict=True, reason="DEFECT?: heartbeat NOT_PARTICIPANT refusal writes no audit row (presence.py:330)")
def test_heartbeat_non_participant_audit_gap(env):
    """Invariant: a non-participant heartbeat leaves one coded refusal and one audit row."""
    team(env)
    before = len(env.audit())
    r = env.as_("eng3").post(
        P + "/runs/r1/presence/heartbeat", json={"deviceId": "d1", "state": "online"}
    )
    assert r.status_code == 409 and r.json()["detail"]["error"]["code"] == "NOT_PARTICIPANT"
    assert env.audit()[before:] == ["authz.denied"]
