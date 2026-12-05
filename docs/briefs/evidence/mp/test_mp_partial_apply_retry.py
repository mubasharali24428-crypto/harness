"""Batch 17 V1 draft: retry after a partially applied staged group.

Real staging.py, real collab/approval routes, real api apply route; only the stdlib disk calls
Path.unlink / Path.mkdir / Path.write_bytes / shutil.copymode / shutil.copy2 are wrapped, one
injection at a time. Pins CURRENT behaviour; no ruling on whether a retry should need a human
complete(ok=false). Copy to the snapshot's section4/tests/unit together with
test_mp_apply_path_real.py and test_mp_apply_failure_injection.py.
"""

import asyncio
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


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8] if p.exists() else "-"


def snap(ws, root):
    st = root / ".staged/r1"
    base = root / ".baseline/r1"
    man = json.loads((st / "manifest.json").read_text()) if (st / "manifest.json").exists() else {}
    return (h(ws / "a"), h(ws / "b"), h(base / "a") if base.exists() else "?",
            h(base / "b") if base.exists() else "?", h(st / "files/a"), h(st / "files/b"),
            tuple(sorted(man)))


def rows(f):
    return [(r.state, r.outcome) for r in q(
        f, "SELECT state, outcome FROM high_impact_approvals WHERE run_id='r1'"
           " ORDER BY created_at, id")]


def new_client():
    """A restart shape: a fresh TestClient on the SAME app state, DB and staging directory."""
    app = FastAPI()
    app.include_router(orch_router)
    app.dependency_overrides[get_principal] = lambda: Principal(
        userId="lead", teamId=USERS["lead"][0], role=USERS["lead"][1])
    return TestClient(app)


def scenario(env, monkeypatch, tmp_path):
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "b").write_bytes(B_NEW)
    return setup_staged(env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)


# after-inject snapshot, claim2/apply2 codes, complete status/state, regeneration kind,
# final HTTP status, final snapshot, final approval rows.
POINTS = {
    ("unlink", 2): (("d9087670", "f30115c0", "50395184", "f30115c0", "d9087670", "f4fd4c7a", ("a", "b")),
                    "new_pending", 200,
                    ("d9087670", "f4fd4c7a", "d9087670", "f4fd4c7a", "-", "-", ()),
                    [("failed", "partial"), ("completed", "applied 2 file(s)")]),
    ("unlink", 3): (("d9087670", "f30115c0", "d9087670", "f30115c0", "d9087670", "f4fd4c7a", ("a", "b")),
                    "new_pending", 200,
                    ("d9087670", "f4fd4c7a", "d9087670", "f4fd4c7a", "-", "-", ()),
                    [("failed", "partial"), ("completed", "applied 2 file(s)")]),
    ("mkdir", 2): (("d9087670", "f30115c0", "-", "f30115c0", "d9087670", "f4fd4c7a", ("a", "b")),
                   "new_pending", 200,
                   ("d9087670", "f4fd4c7a", "d9087670", "f4fd4c7a", "-", "-", ()),
                   [("failed", "partial"), ("completed", "applied 2 file(s)")]),
    ("write_bytes", 1): (("-", "f30115c0", "50395184", "f30115c0", "d9087670", "f4fd4c7a", ("a", "b")),
                         "new_pending", 200,
                         ("d9087670", "f4fd4c7a", "d9087670", "f4fd4c7a", "-", "-", ()),
                         [("failed", "partial"), ("completed", "applied 2 file(s)")]),
    ("copymode", 2): (("d9087670", "f4fd4c7a", "d9087670", "f30115c0", "-", "f4fd4c7a", ("a", "b")),
                      "pending_groups_raises", None,
                      ("d9087670", "f4fd4c7a", "d9087670", "f30115c0", "-", "f4fd4c7a", ("a", "b")),
                      [("failed", "partial")]),
    ("copy2", 1): (("d9087670", "f30115c0", "-", "f30115c0", "d9087670", "f4fd4c7a", ("a", "b")),
                   "new_pending", 200,
                   ("d9087670", "f4fd4c7a", "d9087670", "f4fd4c7a", "-", "-", ()),
                   [("failed", "partial"), ("completed", "applied 2 file(s)")]),
}


@pytest.mark.parametrize("kind,nth", list(POINTS), ids=[f"{k}-{n}" for k, n in POINTS])
def test_full_retry_sequence_is_pinned(env, monkeypatch, tmp_path, kind, nth):
    """inject -> complete(ok=false) -> regenerate -> decide -> clean apply -> restart-shaped read."""
    as_, f, ws, root, group, a = scenario(env, monkeypatch, tmp_path)
    decide(as_, a)
    inj = Injector(monkeypatch, kind, nth)
    inj.install()
    inj.armed = True
    with pytest.raises(OSError):
        as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    inj.armed = False
    assert inj.fired
    after_inject = snap(ws, root)
    assert astate(f, a["id"]).state == "executing"

    # the stuck row cannot be claimed or applied a second time
    claim2 = as_("lead").post(f"{P}/r1/approvals/{a['id']}/claim", json={"digest": a["digest"]})
    apply2 = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert claim2.status_code == 409 and code(claim2) == "NOT_APPROVED"
    assert apply2.status_code == 409 and code(apply2) == "NOT_APPROVED"

    done = as_("lead").post(f"{P}/r1/approvals/{a['id']}/complete",
                            json={"ok": False, "outcome": "partial"})
    assert done.status_code == 200 and done.json()["state"] == "failed"
    assert rows(f) == [("failed", "partial")]

    try:
        groups = staging.pending_groups("r1", str(root))
        regen = asyncio.run(collab.ensure_staged_approvals(
            api._service.session_factory, "team-a", "r1", groups))
        regen_kind = "reuse" if any(x["id"] == a["id"] for x in regen) else "new_pending"
        if not regen:
            regen_kind = "none"
    except FileNotFoundError:
        regen, regen_kind = [], "pending_groups_raises"
    if regen and regen_kind == "new_pending":
        fresh = regen[0]
        assert fresh["id"] != a["id"] and fresh["state"] == "pending"
        ok = as_("lead").post(f"{P}/r1/approvals/{fresh['id']}/decision",
                              json={"approve": True, "digest": fresh["digest"]})
        assert ok.status_code == 200, ok.text
        applied = as_("lead").post(f"{P}/r1/approvals/{fresh['id']}/apply",
                                   json={"digest": fresh["digest"]})
        final_status = applied.status_code
    else:
        final_status = None

    client2 = new_client()
    listed = client2.get(f"{P}/r1/approvals")
    assert listed.status_code == 200
    final = snap(ws, root)
    expected = POINTS[(kind, nth)]
    assert (after_inject, regen_kind, final_status, final, rows(f)) == expected


def test_restart_client_can_finish_and_retry_the_stuck_row(env, monkeypatch, tmp_path):
    """A new TestClient on the same DB and staging dir sees the executing row and can recover it."""
    as_, f, ws, root, group, a = scenario(env, monkeypatch, tmp_path)
    decide(as_, a)
    inj = Injector(monkeypatch, "unlink", 2)
    inj.install()
    inj.armed = True
    with pytest.raises(OSError):
        as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    inj.armed = False
    client2 = new_client()
    assert astate(f, a["id"]).state == "executing"  # same DB the fresh client sees
    done = client2.post(f"{P}/r1/approvals/{a['id']}/complete",
                        json={"ok": False, "outcome": "restart"})
    assert done.status_code == 200 and astate(f, a["id"]).state == "failed"
    fresh = asyncio.run(collab.ensure_staged_approvals(
        api._service.session_factory, "team-a", "r1",
        staging.pending_groups("r1", str(root))))[0]
    assert client2.post(f"{P}/r1/approvals/{fresh['id']}/decision",
                        json={"approve": True, "digest": fresh["digest"]}).status_code == 200
    applied = client2.post(f"{P}/r1/approvals/{fresh['id']}/apply",
                           json={"digest": fresh["digest"]})
    assert applied.status_code == 200
    assert (ws / "a").read_bytes() == A_NEW and (ws / "b").read_bytes() == B_NEW
