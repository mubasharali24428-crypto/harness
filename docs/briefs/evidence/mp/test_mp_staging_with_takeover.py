"""Batch 17 V4 draft: a staged approval group combined with a control-lease takeover.

The `ctl` fixture already mounts BOTH the orchestrator api router (request/decide/claim/apply) and
control.router on one app with one DB and presence tables; `setup_staged` only redirects
`api._staging_root`. Real requests throughout; the only double in cell 4 is the injected OSError.
Pins CURRENT behaviour; no ruling.
"""

import asyncio

import pytest

from harness_orchestrator import api, collab, staging
from tests.unit.test_collab_backend import P  # noqa: F401
from tests.unit.test_control import C, audit, ctl, hold, join, q  # noqa: F401
from tests.unit.test_mp_apply_failure_injection import Injector  # noqa: F401
from tests.unit.test_mp_apply_path_real import astate, decide, setup_staged  # noqa: F401

A_OLD, A_NEW = b"a-old\n", b"a-new\n"
B_OLD, B_NEW = b"b-old\n", b"b-new\n"


def code(r):
    return r.json()["detail"]["error"]["code"]


def staged(env, monkeypatch, tmp_path):
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "b").write_bytes(B_NEW)
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)
    join(as_, "eng3")
    return as_, f, ws, root, group, a


def quiet_takeover(as_, seconds=61):
    as_.clock.advance(seconds)
    r = as_("eng3").post(f"{C}/r1/control/acquire")
    assert r.status_code == 200 and r.json()["takeover"] is True, r.text
    return r


def audit_actions(f):
    return [r.action for r in q(f, "SELECT action FROM audit_log ORDER BY seq")]


def apply(as_, a, who="lead"):
    return as_(who).post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})


def test_new_leader_can_decide_and_apply_a_staged_group(ctl, monkeypatch, tmp_path):
    as_, f, ws, root, group, a = staged(ctl, monkeypatch, tmp_path)
    quiet_takeover(as_)
    r = as_("eng3").post(f"{P}/r1/approvals/{a['id']}/decision",
                         json={"approve": True, "digest": a["digest"]})
    assert r.status_code == 200 and astate(f, a["id"]).state == "approved"
    ap = apply(as_, a, "eng3")
    assert ap.status_code == 200 and astate(f, a["id"]).state == "completed"
    assert (ws / "a").read_bytes() == A_NEW and (ws / "b").read_bytes() == B_NEW
    acts = [x for x in audit_actions(f) if x in ("control.acquired", "approval.decided", "approval.completed")]
    print("AUDIT-CELL1", acts[-6:])
    assert acts.count("control.acquired") == 1 and acts[-1] == "approval.completed"
    assert audit(f, "control.acquired")[-1]["takeover"] == "holder_disconnected"


def test_old_leader_cannot_decide_or_apply_after_a_takeover(ctl, monkeypatch, tmp_path):
    as_, f, ws, root, group, a = staged(ctl, monkeypatch, tmp_path)
    quiet_takeover(as_)
    d = as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision",
                         json={"approve": True, "digest": a["digest"]})
    ap = apply(as_, a, "lead")
    assert d.status_code == 403 and code(d) == "NOT_LEADER"
    assert ap.status_code == 403 and code(ap) == "NOT_LEADER"
    assert astate(f, a["id"]).state == "pending"
    assert (ws / "a").read_bytes() == A_OLD


def test_approved_by_old_leader_applied_by_new(ctl, monkeypatch, tmp_path):
    as_, f, ws, root, group, a = staged(ctl, monkeypatch, tmp_path)
    decide(as_, a)  # old leader approves
    assert astate(f, a["id"]).state == "approved"
    quiet_takeover(as_)
    old = apply(as_, a, "lead")
    assert old.status_code == 403 and code(old) == "NOT_LEADER"
    new = apply(as_, a, "eng3")
    assert new.status_code == 200 and astate(f, a["id"]).state == "completed"
    assert (ws / "b").read_bytes() == B_NEW


def test_executing_after_an_injected_failure_and_takeover_only_new_leader_can_finish(
        ctl, monkeypatch, tmp_path):
    """A staged approval's requester is `system:staging`, so after the takeover only the new leader
    is an executor (collab.py:1170-1173); the old leader and an ordinary engineer are not."""
    as_, f, ws, root, group, a = staged(ctl, monkeypatch, tmp_path)
    decide(as_, a)
    inj = Injector(monkeypatch, "unlink", 2)
    inj.install()
    inj.armed = True
    with pytest.raises(OSError):
        apply(as_, a, "lead")
    inj.armed = False
    assert astate(f, a["id"]).state == "executing"  # the apply route claimed before the error
    quiet_takeover(as_)
    for who in ("lead", "eng2"):
        r = as_(who).post(f"{P}/r1/approvals/{a['id']}/complete",
                          json={"ok": False, "outcome": who})
        assert r.status_code == 403 and code(r) == "NOT_LEADER"
    done = as_("eng3").post(f"{P}/r1/approvals/{a['id']}/complete",
                            json={"ok": False, "outcome": "new-leader"})
    assert done.status_code == 200 and astate(f, a["id"]).state == "failed"
    fresh = asyncio.run(collab.ensure_staged_approvals(
        api._service.session_factory, "team-a", "r1",
        staging.pending_groups("r1", str(root))))
    assert fresh and fresh[0]["state"] == "pending"  # the new leader can retry
    assert all(r["id"] != a["id"] for r in fresh)


def test_takeover_touches_no_approval_rows(ctl, monkeypatch, tmp_path):
    """The takeover writes control.acquired only: no approval.* audit row and no state change."""
    as_, f, ws, root, group, a = staged(ctl, monkeypatch, tmp_path)
    before = astate(f, a["id"]).state
    prior = len(audit_actions(f))
    quiet_takeover(as_)
    added = audit_actions(f)[prior:]
    assert "control.acquired" in added and not any(x.startswith("approval.") for x in added)
    assert astate(f, a["id"]).state == before
