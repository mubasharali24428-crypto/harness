"""Batch 19 X1 draft: behaviour of missing-staged-copy diffs in patched snapshots.

Run in a snapshot with a text-only diff applied. Prints the groups/approvals for cases A-D and a
healthy stage; asserts the route answers 200 (the unpatched code raises) and files exactly one
approval. Copy to section4/tests/unit with the X1 pinned draft and its imports.
"""
import json
import pytest
from harness_orchestrator import staging
from tests.unit.test_collab_backend import P, env, q  # noqa: F401
from tests.unit.test_mp_staged_copy_cases import build, setup, CASES  # noqa: F401


@pytest.mark.parametrize("case", CASES + ["healthy"])
def test_diff_outcome(env, monkeypatch, tmp_path, case):
    if case == "healthy":
        as_, f, ws, root, group, a = setup(env, monkeypatch, tmp_path)
    else:
        as_, f, ws, root, group, a = build(case, env, monkeypatch, tmp_path)
    man = json.loads((root / ".staged/r1/manifest.json").read_text())
    staged = sorted(p.name for p in (root / ".staged/r1/files").glob("*"))
    rc = as_("lead").post(f"{P}/r1/staged/approvals")
    print("DIFF", case, "manifest", man, "staged", staged)
    print("DIFF", case, "status", rc.status_code)
    out = rc.json()["approvals"] if rc.status_code == 200 else []
    print("DIFF", case, "filed", [(x["digest"][:8], x["state"]) for x in out])
    rows = q(f, "SELECT paths, state FROM high_impact_approvals WHERE run_id='r1' ORDER BY created_at,id")
    print("DIFF", case, "paths", [(json.loads(r.paths), r.state) for r in rows])
    assert rc.status_code == 200, rc.text
    assert len(rows) == 1
    if case == "healthy":
        assert json.loads(rows[0].paths) == ["a", "b"]
