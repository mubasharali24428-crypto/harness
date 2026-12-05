"""Batch 18 W6 draft: a control-lease takeover WHILE an apply_group is in flight.

The apply route runs staging.apply_group in asyncio.to_thread (api.py:1395). A blocker wraps
Path.write_bytes so the worker thread pauses at the first write of file a (after a's unlink).
A SECOND TestClient in a second thread shares the same app routers, DB and staging root. The
main thread advances the fake clock 61 s and lets eng3 acquire the lease, then releases the worker.
Real routes throughout; only the disk call is wrapped. Pins CURRENT behaviour; no ruling.
Copy to snapshot section4/tests/unit next to the V4/batch17 drafts.
"""

import threading

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pathlib import Path

from harness_orchestrator import api, collab, staging
from harness_orchestrator.api import get_principal
from harness_orchestrator.api import router as orch_router
from harness_orchestrator.control import router as control_router
from tests.unit.test_collab_backend import P, q  # noqa: F401
from tests.unit.test_control import C, audit, ctl, join, principal  # noqa: F401
from tests.unit.test_mp_apply_path_real import astate, decide, setup_staged  # noqa: F401

A_OLD, A_NEW, B_OLD, B_NEW = b"a-old\n", b"a-new\n", b"b-old\n", b"b-new\n"


def code(r):
    return r.json()["detail"]["error"]["code"]


def thread_client():
    """A fresh TestClient sharing the app routers, DB (api._service) and staging root."""
    app = FastAPI()
    app.include_router(orch_router)
    app.include_router(control_router)
    app.dependency_overrides[get_principal] = lambda: principal("lead")
    return TestClient(app)


class Blocker:
    """Pause the FIRST Path.write_bytes call in the worker thread until release is set."""

    def __init__(self, monkeypatch, where="write_bytes"):
        self.entered, self.release, self.n = threading.Event(), threading.Event(), 0
        self.armed = False
        real = Path.write_bytes
        if where == "write_bytes":
            def spy(p, *a, **kw):
                if self.armed:
                    self.n += 1
                    if self.n == 1:
                        self.entered.set()
                        assert self.release.wait(timeout=15), "blocked worker never released"
                return real(p, *a, **kw)
            monkeypatch.setattr(Path, "write_bytes", spy)
        else:  # pause at the start, before claim_approval
            real_claim = collab.claim_approval
            def spy2(*a, **kw):
                self.entered.set()
                assert self.release.wait(timeout=15), "blocked claim never released"
                return real_claim(*a, **kw)
            monkeypatch.setattr(collab, "claim_approval", spy2)


def staged(ctl, monkeypatch, tmp_path):
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "b").write_bytes(B_NEW)
    as_, f, ws, root, group, a = setup_staged(
        ctl, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)
    join(as_, "eng3")
    return as_, f, ws, root, group, a


def run_takeover_during_apply(ctl, monkeypatch, tmp_path, where="write_bytes"):
    as_, f, ws, root, group, a = staged(ctl, monkeypatch, tmp_path)
    decide(as_, a)  # old leader approves while still leader
    blocker = Blocker(monkeypatch, where)
    blocker.armed = (where == "write_bytes")
    if where == "claim":
        pass  # the claim wrapper always fires; armed is irrelevant
    result = {}

    def worker():
        try:
            r = thread_client().post(f"{P}/r1/approvals/{a['id']}/apply",
                                     json={"digest": a["digest"]})
            result["status"], result["body"] = r.status_code, r.text[:400]
        except Exception as e:  # noqa: BLE001
            result["exc"] = f"{type(e).__name__}: {str(e)[:300]}"

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    assert blocker.entered.wait(timeout=15), "worker never reached the pause point"
    # takeover on the main thread while the worker is paused
    as_.clock.advance(61)
    take = as_("eng3").post(f"{C}/r1/control/acquire")
    blocker.release.set()
    t.join(timeout=25)
    assert not t.is_alive(), "worker did not finish"
    return as_, f, ws, root, a, result, take, blocker


@pytest.mark.parametrize("where", ["write_bytes", "claim"], ids=["during-apply", "before-claim"])
def test_takeover_during_apply(ctl, monkeypatch, tmp_path, where):
    as_, f, ws, root, a, result, take, blocker = run_takeover_during_apply(
        ctl, monkeypatch, tmp_path, where)
    acts = [r.action for r in q(f, "SELECT action FROM audit_log ORDER BY seq")]
    acted = [x for x in acts if x.startswith("control.") or x.startswith("approval.")]
    after_apply = astate(f, a["id"])
    bytes_after_apply = ((ws / "a").read_bytes(), (ws / "b").read_bytes())
    lead_done = as_("lead").post(f"{P}/r1/approvals/{a['id']}/complete",
                                 json={"ok": False, "outcome": "lead"})
    new_done = as_("eng3").post(f"{P}/r1/approvals/{a['id']}/complete",
                                json={"ok": False, "outcome": "eng3"})
    if where == "write_bytes":
        # the claim ran as the old leader; apply_group lands both files in the worker thread,
        # then complete_approval is refused because the leader changed mid-apply.
        assert take.status_code == 200 and take.json()["takeover"] is True
        assert result["status"] == 403 and '"code":"NOT_LEADER"' in result["body"]
        assert bytes_after_apply == (A_NEW, B_NEW)
        assert after_apply == ("executing", None)
        assert acted == ["approval.requested", "approval.approved", "approval.claimed",
                         "control.acquired"]
        assert lead_done.status_code == 403 and code(lead_done) == "NOT_LEADER"
        assert new_done.status_code == 200 and astate(f, a["id"])[0] == "failed"
    else:
        # the worker paused BEFORE claim; after the takeover the old actor's claim is refused
        assert result["status"] == 403
        assert bytes_after_apply == (A_OLD, B_OLD)
        assert after_apply == ("approved", None)
        assert acted == ["approval.requested", "approval.approved", "control.acquired"]
        assert lead_done.status_code == 403 and code(lead_done) == "NOT_LEADER"
        assert new_done.status_code == 409 and code(new_done) == "NOT_EXECUTING"
