"""Batch 13 R6 draft: a row left in executing after a crash.

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Executing is reached only through real routes
(request -> decide -> claim). Pins current behaviour; the recovery question stays open.
"""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from tests.unit.test_collab_backend import (  # noqa: F401
    P, PROPOSAL, env, lead_run, new_approval,
)

T0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)


@pytest.fixture()
def frozen(env, monkeypatch):
    as_, f = env

    async def add_col():
        async with f() as db:
            cols = {r[1] for r in (await db.execute(text("PRAGMA table_info(projects)"))).all()}
            if "workspace_id" not in cols:
                await db.execute(text("ALTER TABLE projects ADD COLUMN workspace_id VARCHAR(36)"))
                await db.commit()

    asyncio.run(add_col())
    clock = {"t": T0}
    monkeypatch.setattr("harness_orchestrator.collab.db_now", lambda: clock["t"])
    lead_run(as_)
    a = new_approval(as_)
    assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                            json={"approve": True, "digest": a["digest"]}).status_code == 200
    assert as_("eng2").post(f"{P}/r1/approvals/{a['id']}/claim",
                            json={"digest": a["digest"]}).status_code == 200
    clock["t"] = T0 + timedelta(hours=2)
    return as_, f, a, clock


def code(r):
    return r.json()["detail"]["error"]["code"]


def test_listing_still_shows_executing_after_two_hours(frozen):
    """pins current behaviour: a long-executing row is still listed in that state."""
    as_, f, a, clock = frozen
    row = [x for x in as_("view").get(f"{P}/r1/approvals").json()["approvals"] if x["id"] == a["id"]][0]
    assert row["state"] == "executing"


@pytest.mark.parametrize("actor", ["eng2", "lead", "boss"], ids=["requester", "leader", "third"])
def test_claim_again_is_refused_for_every_actor(frozen, actor):
    """pins current behaviour: a second claim never succeeds, even two hours later."""
    as_, f, a, clock = frozen
    r = as_(actor).post(f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]})
    assert (r.status_code, code(r)) in ((409, "NOT_APPROVED"), (403, "NOT_LEADER"))


@pytest.mark.parametrize("actor", ["eng2", "lead", "boss"], ids=["requester", "leader", "third"])
def test_decide_is_refused_for_every_actor(frozen, actor):
    """pins current behaviour: an executing row is not pending, so no one can decide it."""
    as_, f, a, clock = frozen
    r = as_(actor).post(f"{P}/r1/approvals/{a['id']}/decision",
                        json={"approve": True, "digest": a["digest"]})
    assert r.status_code in (403, 409)
    assert code(r) in ("NOT_LEADER", "NOT_PENDING")


@pytest.mark.parametrize("actor", ["eng2", "lead", "boss"], ids=["requester", "leader", "third"])
def test_amend_is_refused_for_every_actor(frozen, actor):
    """pins current behaviour: an executing row is terminal for amendment."""
    as_, f, a, clock = frozen
    r = as_(actor).put(f"{P}/r1/approvals/{a['id']}", json=PROPOSAL)
    assert r.status_code in (403, 409)
    assert code(r) in ("NOT_REQUESTER", "NOT_AMENDABLE")


@pytest.mark.parametrize("ok", [True, False], ids=["ok", "not_ok"])
def test_completer_can_finish_even_after_two_hours(frozen, ok):
    """pins current behaviour: the requester (an executor) can still complete an old executing row."""
    as_, f, a, clock = frozen
    r = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/complete", json={"ok": ok, "outcome": "x"})
    assert r.status_code == 200
    assert r.json()["state"] == ("completed" if ok else "failed")


def test_new_leader_can_complete_as_executor(frozen):
    """pins current behaviour: a new leader is an executor and may complete the old row."""
    as_, f, a, clock = frozen
    assert as_("boss").post(f"{P}/r1/join").status_code == 200
    h = as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "boss"}).json()["handoffId"]
    assert as_("boss").post(f"{P}/r1/handoff/{h}", json={"accept": True}).status_code == 200
    r = as_("boss").post(f"{P}/r1/approvals/{a['id']}/complete", json={"ok": True, "outcome": "x"})
    assert r.status_code == 200 and r.json()["state"] == "completed"
