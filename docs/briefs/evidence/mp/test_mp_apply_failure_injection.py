"""Gap-closing draft G2 (batch 15 T1 holes): disk errors injected INSIDE the real `staging.apply_group`.

Copy to the snapshot's section4/tests/unit/ next to test_mp_apply_path_real.py (its fixtures are reused). The staging
module and the approval routes are real. The only doubles are the stdlib calls `apply_group` makes against the disk
(`Path.unlink`, `Path.mkdir`, `Path.write_bytes`, `shutil.copymode`, `shutil.copy2`), made to raise OSError at the n-th
call of ONE kind, armed only after the approval exists. Each case records where the TARGET ends up. Pins CURRENT
behaviour; no ruling on whether apply should be atomic.

Call order inside apply_group for the two-path modify group [a, b] (both existing, both changed, staging.py:296-319):
  per file: tpath.unlink, tpath.parent.mkdir, write_bytes, copymode, base.unlink, base.parent.mkdir, copy2, src.unlink
  counted across both files: unlink 1-3 (a: target, baseline, staged) and 4-6 (b); mkdir 1-2 (a) and 3-4 (b);
  write_bytes/copymode/copy2: 1 (a), 2 (b).
Added (new) files are NOT withheld at all (`Change.high_impact`, staging.py:57-60: only deleted, symlink or a modified file
of at least HARNESS_SUBSTANTIAL_LINES lines), so a two-file group needs two modified files.
"""

import hashlib
import shutil
from pathlib import Path

import pytest

from harness_orchestrator import staging
from tests.unit.test_mp_apply_path_real import astate, code, decide, setup_staged  # noqa: F401
from tests.unit.test_collab_backend import P, env, lead_run, q  # noqa: F401


def h(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8] if p.exists() else "-"


def snap(ws, root):
    st = root / ".staged/r1"
    base = root / ".baseline/r1" if (root / ".baseline/r1").exists() else None
    return {
        "a": h(ws / "a"), "b": h(ws / "b"),
        "base_a": h(base / "a") if base else "?", "base_b": h(base / "b") if base else "?",
        "staged_a": h(st / "files/a"), "staged_b": h(st / "files/b"),
    }


A_OLD, A_NEW, B_OLD, B_NEW = b"a-old\n", b"a-new\n", b"b-old\n", b"b-new\n"


def two_file_scenario(env, monkeypatch, tmp_path):
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "b").write_bytes(B_NEW)

    as_, f, ws, root, group, a = setup_staged(env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)
    assert sorted(group.paths) == ["a", "b"] and group.action == "modify", (group.paths, group.action)
    decide(as_, a)
    return as_, f, ws, root, group, a


class Injector:
    def __init__(self, monkeypatch, kind, nth):
        self.kind, self.nth, self.n, self.fired, self.armed = kind, nth, 0, False, False
        self.mp = monkeypatch

    def wrap(self, owner, name, kind):
        real = getattr(owner, name)
        inj = self

        def spy(*args, **kw):
            if inj.armed and kind == inj.kind:
                inj.n += 1
                if inj.n == inj.nth:
                    inj.fired = True
                    raise OSError(28, f"injected {kind}#{inj.nth}")
            return real(*args, **kw)

        self.mp.setattr(owner, name, spy)

    def install(self):
        self.wrap(Path, "unlink", "unlink")
        self.wrap(Path, "mkdir", "mkdir")
        self.wrap(Path, "write_bytes", "write_bytes")
        self.wrap(shutil, "copymode", "copymode")
        self.wrap(shutil, "copy2", "copy2")


# (kind, nth): where the error is raised, per the call order in the module docstring.
CASES = (
    [("unlink", n) for n in range(1, 7)] + [("mkdir", n) for n in range(1, 5)]
    + [("write_bytes", n) for n in (1, 2)] + [("copymode", n) for n in (1, 2)] + [("copy2", n) for n in (1, 2)]
)

# Observed outcome for each injection point (filled from the discovery run; see the doc table).
# value = (target a, target b, baseline a, baseline b, staged a, staged b, approval state)
EXPECTED = {
    "unlink#1": ('50395184', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "unlink#2": ('d9087670', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "unlink#3": ('d9087670', 'f30115c0', 'd9087670', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "unlink#4": ('d9087670', 'f30115c0', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', 'executing'),
    "unlink#5": ('d9087670', 'f4fd4c7a', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', 'executing'),
    "unlink#6": ('d9087670', 'f4fd4c7a', 'd9087670', 'f4fd4c7a', '-', 'f4fd4c7a', 'executing'),
    "mkdir#1": ('-', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "mkdir#2": ('d9087670', 'f30115c0', '-', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "mkdir#3": ('d9087670', '-', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', 'executing'),
    "mkdir#4": ('d9087670', 'f4fd4c7a', 'd9087670', '-', '-', 'f4fd4c7a', 'executing'),
    "write_bytes#1": ('-', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "write_bytes#2": ('d9087670', '-', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', 'executing'),
    "copymode#1": ('d9087670', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "copymode#2": ('d9087670', 'f4fd4c7a', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', 'executing'),
    "copy2#1": ('d9087670', 'f30115c0', '-', 'f30115c0', 'd9087670', 'f4fd4c7a', 'executing'),
    "copy2#2": ('d9087670', 'f4fd4c7a', 'd9087670', '-', '-', 'f4fd4c7a', 'executing'),
}


def run_case(env, monkeypatch, tmp_path, kind, nth):
    as_, f, ws, root, group, a = two_file_scenario(env, monkeypatch, tmp_path)
    before = snap(ws, root)
    inj = Injector(monkeypatch, kind, nth)
    inj.install()
    inj.armed = True
    status, exc = None, None
    try:
        r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
        status = r.status_code
    except Exception as e:  # noqa: BLE001 - OSError escapes the route (api.py:1396-1402 catches StagingError only)
        exc = type(e).__name__
    inj.armed = False
    after = snap(ws, root)
    return inj.fired, status, exc, before, after, astate(f, a["id"]).state


@pytest.mark.parametrize("kind,nth", CASES, ids=[f"{k}#{n}" for k, n in CASES])
def test_injected_disk_error_leaves_a_pinned_state(env, monkeypatch, tmp_path, kind, nth):
    """pins current behaviour, not a ruling: the injection fires, the OSError escapes, and the tuple below is what is left."""
    fired, status, exc, before, after, state = run_case(env, monkeypatch, tmp_path, kind, nth)
    assert fired, "the injection point was never reached (call order changed)"
    assert exc == "OSError" and status is None
    key = f"{kind}#{nth}"
    assert (after["a"], after["b"], after["base_a"], after["base_b"],
                after["staged_a"], after["staged_b"], state) == EXPECTED[key]


def test_a_clean_run_of_the_same_scenario_lands_both_files(env, monkeypatch, tmp_path):
    """control for the table: with no injection both targets and both baselines equal the reviewed bytes."""
    as_, f, ws, root, group, a = two_file_scenario(env, monkeypatch, tmp_path)
    r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    assert r.status_code == 200 and astate(f, a["id"]).state == "completed"
    s = snap(ws, root)
    assert s["a"] == s["base_a"] == hashlib.sha256(A_NEW).hexdigest()[:8]
    assert s["b"] == s["base_b"] == hashlib.sha256(B_NEW).hexdigest()[:8]
    assert s["staged_a"] == s["staged_b"] == "-"


def test_action_mismatch_is_refused_with_its_own_message(env, monkeypatch, tmp_path):
    """staging.py:266-267: a path staged as `modify` cannot be applied as `delete`, with the guard's own message."""
    as_, f, ws, root, group, a = two_file_scenario(env, monkeypatch, tmp_path)
    with pytest.raises(staging.StagingError, match="not staged for this action"):
        staging.apply_group("r1", str(ws), str(root), "delete", ["a", "b"], group.digest)
    assert (ws / "a").read_bytes() == A_OLD  # nothing was touched


def test_an_added_file_is_not_withheld_and_never_reaches_approval(env, monkeypatch, tmp_path):
    """Change.high_impact (staging.py:57-60): a NEW file is low impact; it stays in the workspace, in no group."""
    def mutate(w):
        (w / "a").write_bytes(A_NEW)
        (w / "brand-new").write_bytes(b"x\n" * 500)

    as_, f, ws, root, group, a = setup_staged(env, monkeypatch, tmp_path, {"a": A_OLD}, mutate)
    assert group.paths == ["a"]
    assert (ws / "brand-new").exists()


# ------------------------------------------------------------ full state table
# Hash legend: 50395184=a-old, f30115c0=b-old, d9087670=a-new, f4fd4c7a=b-new, -=absent.
# Tuple = (fired, exception, HTTP status, target a, target b, baseline a, baseline b,
#          staged a, staged b, on-disk manifest, approval state, approval outcome, regeneration).
FULL = {
    ('modify', 'unlink', 1): (True, 'OSError', None, '50395184', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'reuse'),
    ('modify', 'unlink', 2): (True, 'OSError', None, 'd9087670', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'reuse'),
    ('modify', 'unlink', 3): (True, 'OSError', None, 'd9087670', 'f30115c0', 'd9087670', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'new_pending'),
    ('modify', 'unlink', 4): (True, 'OSError', None, 'd9087670', 'f30115c0', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'unlink', 5): (True, 'OSError', None, 'd9087670', 'f4fd4c7a', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'unlink', 6): (True, 'OSError', None, 'd9087670', 'f4fd4c7a', 'd9087670', 'f4fd4c7a', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'mkdir', 1): (True, 'OSError', None, '-', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'reuse'),
    ('modify', 'mkdir', 2): (True, 'OSError', None, 'd9087670', 'f30115c0', '-', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'new_pending'),
    ('modify', 'mkdir', 3): (True, 'OSError', None, 'd9087670', '-', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'mkdir', 4): (True, 'OSError', None, 'd9087670', 'f4fd4c7a', 'd9087670', '-', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'write_bytes', 1): (True, 'OSError', None, '-', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'reuse'),
    ('modify', 'write_bytes', 2): (True, 'OSError', None, 'd9087670', '-', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'copymode', 1): (True, 'OSError', None, 'd9087670', 'f30115c0', '50395184', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'reuse'),
    ('modify', 'copymode', 2): (True, 'OSError', None, 'd9087670', 'f4fd4c7a', 'd9087670', 'f30115c0', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('modify', 'copy2', 1): (True, 'OSError', None, 'd9087670', 'f30115c0', '-', 'f30115c0', 'd9087670', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'new_pending'),
    ('modify', 'copy2', 2): (True, 'OSError', None, 'd9087670', 'f4fd4c7a', 'd9087670', '-', '-', 'f4fd4c7a', ('a', 'b'), 'executing', None, 'pending_groups_raises'),
    ('delete', 'unlink', 1): (True, 'OSError', None, '50395184', 'f30115c0', '50395184', 'f30115c0', '-', '-', ('a', 'b'), 'executing', None, 'reuse'),
    ('delete', 'unlink', 2): (True, 'OSError', None, '-', 'f30115c0', '50395184', 'f30115c0', '-', '-', ('a', 'b'), 'executing', None, 'reuse'),
    ('delete', 'unlink', 3): (True, 'OSError', None, '-', 'f30115c0', '-', 'f30115c0', '-', '-', ('a', 'b'), 'executing', None, 'new_pending'),
    ('delete', 'unlink', 4): (True, 'OSError', None, '-', '-', '-', 'f30115c0', '-', '-', ('a', 'b'), 'executing', None, 'new_pending'),
    ('delete', 'unlink', 5): (False, None, 200, '-', '-', '-', '-', '-', '-', (), 'completed', 'applied 2 file(s)', 'no_pending_groups'),
    ('delete', 'unlink', 6): (False, None, 200, '-', '-', '-', '-', '-', '-', (), 'completed', 'applied 2 file(s)', 'no_pending_groups'),
}


def full_setup(env, monkeypatch, tmp_path, action):
    if action == "modify":
        def mutate(w):
            (w / "a").write_bytes(A_NEW)
            (w / "b").write_bytes(B_NEW)
    else:
        def mutate(w):
            (w / "a").unlink()
            (w / "b").unlink()
    as_, f, ws, root, group, a = setup_staged(
        env, monkeypatch, tmp_path, {"a": A_OLD, "b": B_OLD}, mutate)
    assert group.action == action
    decide(as_, a)
    return as_, f, ws, root, a


def run_full(env, monkeypatch, tmp_path, action, kind, nth):
    import asyncio
    import json
    from harness_orchestrator import api, collab

    as_, f, ws, root, a = full_setup(env, monkeypatch, tmp_path, action)
    inj = Injector(monkeypatch, kind, nth)
    inj.install()
    inj.armed = True
    status, exc = None, None
    try:
        r = as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
        status = r.status_code
    except Exception as e:  # noqa: BLE001 - OSError escapes the TestClient portal
        exc = type(e).__name__
    inj.armed = False
    s = snap(ws, root)
    man = json.loads((root / ".staged/r1/manifest.json").read_text())
    row = astate(f, a["id"])
    try:
        groups = staging.pending_groups("r1", str(root))
        regen = asyncio.run(collab.ensure_staged_approvals(
            api._service.session_factory, "team-a", "r1", groups))
        regen_kind = ("no_pending_groups" if not regen else
                      "reuse" if any(x["id"] == a["id"] for x in regen) else "new_pending")
    except FileNotFoundError:
        regen_kind = "pending_groups_raises"
    return (inj.fired, exc, status, s["a"], s["b"], s["base_a"], s["base_b"],
            s["staged_a"], s["staged_b"], tuple(sorted(man)), row.state, row.outcome, regen_kind)


ALL_CASES = []
for _kind, _ns in (("unlink", range(1, 7)), ("mkdir", range(1, 5)),
                   ("write_bytes", (1, 2)), ("copymode", (1, 2)), ("copy2", (1, 2))):
    ALL_CASES.extend(("modify", _kind, _n) for _n in _ns)
ALL_CASES.extend(("delete", "unlink", _n) for _n in range(1, 7))


@pytest.mark.parametrize("action,kind,nth", ALL_CASES,
                         ids=[f"{a}-{k}-{n}" for a, k, n in ALL_CASES])
def test_full_post_injection_state_is_pinned(env, monkeypatch, tmp_path, action, kind, nth):
    """pin every row of the table: bytes, baseline, staged, manifest, approval, HTTP, regeneration."""
    assert run_full(env, monkeypatch, tmp_path, action, kind, nth) == FULL[(action, kind, nth)]


@pytest.mark.parametrize("action,nth", [("modify", 3), ("delete", 3)], ids=["modify-3", "delete-3"])
def test_regeneration_files_a_new_pending_row_and_leaves_the_stuck_executing_row_alone(
        env, monkeypatch, tmp_path, action, nth):
    """Gap found by the reviewer's control: voiding `executing` rows in ensure_staged_approvals (collab.py, the UPDATE that
    sets `invalidated`) left every test green. After a half-applied group the NEW pending approval is filed next to the
    old row, and the old row is still `executing` (the UPDATE only voids pending/approved)."""
    import asyncio
    from harness_orchestrator import api, collab
    as_, f, ws, root, a = full_setup(env, monkeypatch, tmp_path, action)
    inj = Injector(monkeypatch, "unlink", nth)
    inj.install()
    inj.armed = True
    try:
        as_("lead").post(f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]})
    except Exception:  # noqa: BLE001 - OSError escapes the route
        pass
    inj.armed = False
    regen = asyncio.run(collab.ensure_staged_approvals(
        api._service.session_factory, "team-a", "r1", staging.pending_groups("r1", str(root))))
    assert len(regen) == 1 and regen[0]["id"] != a["id"] and regen[0]["state"] == "pending"
    assert astate(f, a["id"]).state == "executing"
    assert astate(f, regen[0]["id"]).state == "pending"
