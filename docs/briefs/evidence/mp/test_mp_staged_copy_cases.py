"""Batch 19 X1 draft: is a missing staged file 'already landed' or 'lost'?

Builds four fresh states (A copymode#2 wedge, B staged copy deleted after a clean stage with no
apply, C deleted after approval, D hand-written manifest entry for a never-staged path) and pins
what the UNPATCHED code reports: manifest keys, staged listing, target vs baseline bytes, the
approval row, and the three real entry points. Also pins that a healthy two-file stage files one
approval for both paths. Copy to snapshot section4/tests/unit with the batch 17/18 drafts.
"""

import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from harness_orchestrator import api, collab, staging
from harness_contracts import Principal
from harness_orchestrator.api import get_principal, router as orch_router
from tests.unit.test_collab_backend import (  # noqa: F401
    P, USERS, env, get_principal as gp, q,
)
from tests.unit.test_mp_apply_failure_injection import (  # noqa: F401
    A_NEW, A_OLD, B_NEW, B_OLD, Injector,
)
from tests.unit.test_mp_apply_path_real import astate, decide, setup_staged  # noqa: F401


def facts(ws, root):
    st, ba = root / ".staged/r1", root / ".baseline/r1"
    man = json.loads((st / "manifest.json").read_text()) if (st / "manifest.json").exists() else {}
    b = lambda p: p.read_bytes() if p.exists() else None
    return {
        "manifest": man,
        "staged": sorted(p.name for p in (st / "files").glob("*")) if (st / "files").exists() else [],
        "target": {n: b(ws / n) for n in ("a", "b", "c")},
        "baseline": {n: b(ba / n) for n in ("a", "b", "c")},
    }


def approval(f):
    return [(r.state, r.outcome, json.loads(r.paths), r.digest) for r in q(
        f, "SELECT state, outcome, paths, digest FROM high_impact_approvals"
           " WHERE run_id='r1' ORDER BY created_at,id")]


def entry_points(as_, root):
    out = {}
    try:
        groups = staging.pending_groups("r1", str(root))
        out["pending_groups"] = ("OK", [(g.action, g.paths) for g in groups])
    except Exception as e:  # noqa: BLE001
        out["pending_groups"] = ("RAISED", type(e).__name__)
    try:
        r = as_("lead").post(f"{P}/r1/staged/approvals")
        out["staged_route"] = ("STATUS", r.status_code, r.json())
    except Exception as e:  # noqa: BLE001
        out["staged_route"] = ("RAISED", type(e).__name__)
    r = as_("lead").get(f"{P}/r1/approvals")
    out["approvals_route"] = ("STATUS", r.status_code, len(r.json()["approvals"]))
    return out


def new_client():
    app = FastAPI()
    app.include_router(orch_router)
    app.dependency_overrides[get_principal] = lambda: Principal(
        userId="lead", teamId=USERS["lead"][0], role=USERS["lead"][1])
    return TestClient(app)


def setup(env, monkeypatch, tmp_path):
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "b").write_bytes(B_NEW)
    return setup_staged(env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)


def build(case, env, monkeypatch, tmp_path):
    as_, f, ws, root, group, a = setup(env, monkeypatch, tmp_path)
    if case == "A":
        decide(as_, a)
        inj = Injector(monkeypatch, "copymode", 2)
        inj.install(); inj.armed = True
        with pytest.raises(OSError):
            as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
        inj.armed = False
        assert inj.fired
    elif case == "B":
        (root / ".staged/r1/files/b").unlink()
    elif case == "C":
        decide(as_, a)
        (root / ".staged/r1/files/b").unlink()
    elif case == "D":
        mp = root / ".staged/r1/manifest.json"
        man = json.loads(mp.read_text())
        man["c"] = {"action": "modify", "kind": "modified"}
        mp.write_text(json.dumps(man, sort_keys=True))
    return as_, f, ws, root, group, a


CASES = ["A", "B", "C", "D"]


@pytest.mark.parametrize("case", CASES)
def test_missing_staged_copy_cases_are_pinned(env, monkeypatch, tmp_path, case):
    as_, f, ws, root, group, a = build(case, env, monkeypatch, tmp_path)
    fc = facts(ws, root)
    man = fc["manifest"]
    assert set(man) == ({"a", "b", "c"} if case == "D" else {"a", "b"})
    assert all(set(v) == {"action", "kind"} for v in man.values())
    missing = {"A": "a", "B": "b", "C": "b", "D": "c"}[case]
    assert missing not in fc["staged"]
    assert set(fc["staged"]) == ({"a", "b"} if case == "D" else ({"b"} if case == "A" else {"a"}))
    if case == "A":
        assert fc["target"]["a"] == A_NEW and fc["baseline"]["a"] == A_NEW
        assert fc["target"]["b"] == B_NEW and fc["baseline"]["b"] == B_OLD
        assert [x[2] for x in approval(f)] == [["a", "b"]] and approval(f)[0][0] == "executing"
    else:
        assert fc["target"]["a"] == A_OLD and fc["target"]["b"] == B_OLD
        assert fc["baseline"]["a"] == A_OLD and fc["baseline"]["b"] == B_OLD
        want = {"B": "pending", "C": "approved", "D": "pending"}[case]
        assert [x[0] for x in approval(f)] == [want]
        assert approval(f)[0][2] == ["a", "b"] and approval(f)[0][3] == group.digest
    ep = entry_points(as_, root)
    assert ep["pending_groups"] == ("RAISED", "FileNotFoundError")
    assert ep["staged_route"][:2] == ("RAISED", "FileNotFoundError")
    assert ep["approvals_route"] == ("STATUS", 200, 1)


def test_no_per_path_hash_anywhere(env, monkeypatch, tmp_path):
    as_, f, ws, root, group, a = build("B", env, monkeypatch, tmp_path)
    fc = facts(ws, root)
    assert all("hash" not in k.lower() and "digest" not in k.lower() and "sha" not in k.lower()
               for v in fc["manifest"].values() for k in v)
    view = collab._view(q(f, "SELECT * FROM high_impact_approvals WHERE run_id='r1'")[0])
    assert set(view) == {"id", "runId", "action", "paths", "summary", "diff", "digest", "state",
                         "requester", "decidedBy", "decidedAt", "outcome", "expiresAt",
                         "plain", "decisionGrid", "riskTier"}
    assert any(k == "digest" for k in view) and not any("hash" in k for k in view)


def test_healthy_stage_files_one_approval_for_both_paths(env, monkeypatch, tmp_path):
    """The case a fix must NOT change: both staged copies present -> one approval for a and b."""
    as_, f, ws, root, group, a = setup(env, monkeypatch, tmp_path)
    fc = facts(ws, root)
    assert fc["staged"] == ["a", "b"]
    ep = entry_points(as_, root)
    assert ep["pending_groups"] == ("OK", [("modify", ["a", "b"])])
    assert ep["staged_route"][0] == "STATUS" and len(ep["staged_route"][2]["approvals"]) == 1
    assert [x[2] for x in approval(f)] == [["a", "b"]]
