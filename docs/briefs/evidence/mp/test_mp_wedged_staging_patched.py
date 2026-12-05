"""Batch 18 W1 draft: expected behaviour of the text-only pending_groups diff, snap2 only.

Not a production test; pins what the proposed diff does in snap2. Copy to snap2 section4/tests/unit.
"""
import json

import pytest
from harness_orchestrator import staging
from tests.unit.test_collab_backend import P, env, q  # noqa: F401
from tests.unit.test_mp_wedged_staging_route import reach_wedge, state


def test_patched_route_answers_200_for_b_only(env, monkeypatch, tmp_path):
    as_, f, ws, root, group, a = reach_wedge(env, monkeypatch, tmp_path)
    assert state(root) == (["a", "b"], False, True)
    groups = staging.pending_groups("r1", str(root))
    assert [(g.action, g.paths) for g in groups] == [("modify", ["b"])]
    r = as_("lead").post(f"{P}/r1/staged/approvals")
    assert r.status_code == 200
    out = r.json()["approvals"]
    assert len(out) == 1 and out[0]["state"] == "pending" and out[0]["id"] != a["id"]
    row = q(f, "SELECT paths, state FROM high_impact_approvals WHERE id = :i", i=out[0]["id"])[0]
    assert json.loads(row.paths) == ["b"] and row.state == "pending"
