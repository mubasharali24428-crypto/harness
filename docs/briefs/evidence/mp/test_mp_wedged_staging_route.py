"""Batch 18 W1 draft: the wedged staging state (from V1 copymode#2) seen through the REAL routes.

Only stdlib disk calls are injected (copymode #2, one injector). Reaches the state where the
on-disk manifest still lists a whose staged file is gone, so staging.pending_groups raises
FileNotFoundError. Pins CURRENT behaviour; no ruling on recovery. Copy to snapshot
section4/tests/unit next to the batch-17 drafts it imports.
"""

import hashlib
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts import Principal

from harness_orchestrator import api, collab, staging
from harness_orchestrator.api import router as orch_router
from tests.unit.test_collab_backend import (  # noqa: F401
    P, USERS, env, get_principal, lead_run, q,
)
from tests.unit.test_mp_apply_failure_injection import (  # noqa: F401
    A_NEW, A_OLD, B_NEW, B_OLD, Injector,
)
from tests.unit.test_mp_apply_path_real import astate, code, decide, setup_staged


def reach_wedge(env, monkeypatch, tmp_path):
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "b").write_bytes(B_NEW)
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)
    decide(as_, a)
    inj = Injector(monkeypatch, "copymode", 2)
    inj.install()
    inj.armed = True
    with pytest.raises(OSError):
        as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    inj.armed = False
    assert inj.fired
    return as_, f, ws, root, group, a


def fresh_client():
    """restart shape: a new TestClient on the SAME app, DB and staging root."""
    app = FastAPI()
    app.include_router(orch_router)
    app.dependency_overrides[get_principal] = lambda: Principal(
        userId="lead", teamId=USERS["lead"][0], role=USERS["lead"][1])
    return TestClient(app)


def state(root):
    st = root / ".staged/r1"
    man = json.loads((st / "manifest.json").read_text()) if (st / "manifest.json").exists() else {}
    return (sorted(man), (st / "files/a").exists(), (st / "files/b").exists())


def call(fn):
    try:
        r = fn()
        return ("STATUS", r.status_code, r.json())
    except Exception as e:  # noqa: BLE001
        return ("RAISED", type(e).__name__)


def test_wedge_route_matrix(env, monkeypatch, tmp_path):
    """the real routes in the wedged state: only the staging-reading route raises."""
    as_, f, ws, root, group, a = reach_wedge(env, monkeypatch, tmp_path)
    assert state(root) == (["a", "b"], False, True)
    with pytest.raises(FileNotFoundError):
        staging.pending_groups("r1", str(root))

    staged = call(lambda: as_("lead").post(f"{P}/r1/staged/approvals"))
    assert staged[:2] == ("RAISED", "FileNotFoundError")

    approvals = call(lambda: as_("lead").get(f"{P}/r1/approvals"))
    assert approvals[0:2] == ("STATUS", 200)
    assert len(approvals[2]["approvals"]) == 1
    assert approvals[2]["approvals"][0]["state"] == "executing"
    assert approvals[2]["approvals"][0]["paths"] == ["a", "b"]

    roster = call(lambda: as_("lead").get(f"{P}/r1/participants"))
    assert roster[0:2] == ("STATUS", 200)
    assert {p["userId"] for p in roster[2]["participants"]} == {"lead", "eng2", "view"}

    apply = call(lambda: as_("lead").post(
        f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]}))
    assert apply[0:2] == ("STATUS", 409) and code(
        type("R", (), {"json": lambda self: apply[2]})()) == "NOT_APPROVED"

    other_run = call(lambda: as_("lead").post(f"{P}/r2/staged/approvals"))
    assert other_run == ("STATUS", 200, {"approvals": []})

    done = call(lambda: as_("lead").post(
        f"{P}/r1/approvals/{a['id']}/complete", json={"ok": False, "outcome": "partial"}))
    assert done[0:2] == ("STATUS", 200) and done[2]["state"] == "failed"
    again = call(lambda: as_("lead").post(f"{P}/r1/staged/approvals"))
    assert again[:2] == ("RAISED", "FileNotFoundError")


CLEAR = ["stage-again", "del-manifest", "restart-client", "complete-again"]


@pytest.mark.parametrize("action", CLEAR)
def test_what_clears_the_wedge(env, monkeypatch, tmp_path, action):
    as_, f, ws, root, group, a = reach_wedge(env, monkeypatch, tmp_path)
    if action == "stage-again":
        # service.py:2205 calls staging.stage (NOT pending_groups); stage() reads the same
        # staged files in its own _groups() call, so it raises the same FileNotFoundError.
        with pytest.raises(FileNotFoundError):
            staging.stage("r1", str(ws), str(root))
    elif action == "del-manifest":
        (root / ".staged/r1/manifest.json").unlink()
    elif action == "restart-client":
        as_ = lambda u: fresh_client()
    elif action == "complete-again":
        r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/complete",
                             json={"ok": False, "outcome": "partial2"})
        assert r.status_code == 200
    after = call(lambda: as_("lead").post(f"{P}/r1/staged/approvals"))
    if action == "del-manifest":
        assert after == ("STATUS", 200, {"approvals": []})
    else:
        assert after[:2] == ("RAISED", "FileNotFoundError")


PTS = [("unlink", 4), ("unlink", 5), ("unlink", 6), ("mkdir", 3),
       ("write_bytes", 2), ("copy2", 2)]


@pytest.mark.parametrize("kind,nth", PTS, ids=[f"{k}-{n}" for k, n in PTS])
def test_other_points_wedge_the_same_way(env, monkeypatch, tmp_path, kind, nth):
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD},
        lambda w: ((w / "a").write_bytes(A_NEW), (w / "b").write_bytes(B_NEW)))
    decide(as_, a)
    inj = Injector(monkeypatch, kind, nth)
    inj.install()
    inj.armed = True
    with pytest.raises(OSError):
        as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    inj.armed = False
    assert inj.fired
    assert state(root) == (["a", "b"], False, True)
    with pytest.raises(FileNotFoundError):
        staging.pending_groups("r1", str(root))
    assert call(lambda: as_("lead").post(f"{P}/r1/staged/approvals"))[:2] == (
        "RAISED", "FileNotFoundError")
