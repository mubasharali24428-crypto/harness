"""M2 draft: approval digest / replay adversarial probes (design-only, no production edit).

Run from the snapshot's section4/tests/unit/ with the section4 venv and PYTHONPATH
pointing at the snapshot. Findings stay in the hand-back / xfail reason only.
"""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from harness_orchestrator import collab
from tests.unit.test_collab_backend import P, PROPOSAL, env, lead_run, new_approval  # noqa: F401


@pytest.fixture(autouse=True)
def policy(monkeypatch):
    monkeypatch.delenv("HARNESS_PILOT_TEAMS", raising=False)
    monkeypatch.delenv("HARNESS_ALLOW_SELF_APPROVAL", raising=False)


def code(r):
    return r.json()["detail"]["error"]["code"]


def update(factory, sql, **kw):
    async def go():
        async with factory() as db:
            await db.execute(text(sql), kw)
            await db.commit()

    asyncio.run(go())


def decide(as_, aid, digest, who="lead", **extra):
    return as_(who).post(
        f"{P}/r1/approvals/{aid}/decision", json={"approve": True, "digest": digest, **extra}
    )


def claim(as_, aid, digest, who="eng2"):
    return as_(who).post(f"{P}/r1/approvals/{aid}/claim", json={"digest": digest})


# ---------------------------------------------------------------- a: amend after approval


def test_amend_after_approval_voids_old_digest_for_claim(env):
    """Invariant: amending an approved proposal makes the old digest unclaimable."""
    as_, _ = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    amended = as_("eng2").put(
        f"{P}/r1/approvals/{a['id']}",
        json={**PROPOSAL, "diff": "-x\n+y"},
    ).json()
    assert amended["state"] == "pending" and amended["digest"] != a["digest"]
    old = claim(as_, a["id"], a["digest"])
    assert old.status_code == 409 and code(old) == "NOT_APPROVED"
    assert claim(as_, a["id"], amended["digest"]).status_code == 409  # pending, not approved
    assert decide(as_, a["id"], amended["digest"]).status_code == 200
    assert claim(as_, a["id"], amended["digest"], who="eng2").status_code == 200


def test_amend_after_approval_voids_old_digest_for_apply(env, monkeypatch, tmp_path):
    """Invariant: the apply path also refuses the pre-amendment digest."""
    as_, _ = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    amended = as_("eng2").put(
        f"{P}/r1/approvals/{a['id']}", json={**PROPOSAL, "diff": "-x\n+y"}
    ).json()
    from harness_orchestrator import api

    monkeypatch.setattr(api, "_staging_root", lambda: (str(tmp_path), lambda _: str(tmp_path)))
    old = as_("eng2").post(
        f"{P}/r1/approvals/{a['id']}/apply", json={"digest": a["digest"]}
    )
    assert old.status_code == 409 and code(old) == "NOT_APPROVED"


# ---------------------------------------------------------------- b: two claims racing


def test_two_claims_one_approved_row_exactly_one_wins(env):
    """Invariant: two claims of one approved row can move it to executing only once."""
    as_, _ = env
    lead_run(as_)
    a = new_approval(as_)
    assert decide(as_, a["id"], a["digest"]).status_code == 200
    first = claim(as_, a["id"], a["digest"], who="eng2")
    second = claim(as_, a["id"], a["digest"], who="lead")  # leader is also an executor
    outcomes = sorted([first.status_code, second.status_code])
    assert outcomes == [200, 409]
    denied = first if first.status_code == 409 else second
    assert code(denied) == "NOT_APPROVED"
    # Method note: two sequential HTTP calls; the SQLite fixture cannot interleave two
    # transactions, so the compare-and-set is exercised serially, not with real concurrency.
    # Live-PG interleaving stays a reviewer run (test_collab_race_codes_live_pg.py).


# ---------------------------------------------------------------- c: decision replay


def test_decision_replay_same_actor_is_coded_refusal(env):
    """Invariant: a repeated decision with the same requestId never flips state twice."""
    as_, _ = env
    lead_run(as_)
    a = new_approval(as_)
    body = {"approve": True, "digest": a["digest"], "requestId": "replay-1"}
    first = as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision", json=body)
    again = as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision", json=body)
    assert first.status_code == 200 and again.status_code == 409
    assert code(again) == "NOT_PENDING"


def test_decision_replay_different_actor_is_coded_refusal(env):
    """Invariant: a guessed/reused requestId from another actor cannot re-decide a row."""
    as_, _ = env
    lead_run(as_)
    a = new_approval(as_)
    body = {"approve": True, "digest": a["digest"], "requestId": "replay-1"}
    assert as_("lead").post(f"{P}/r1/approvals/{a['id']}/decision", json=body).status_code == 200
    # eng2 is not the leader in this setup: role refusal comes before state replay.
    replay = as_("eng2").post(f"{P}/r1/approvals/{a['id']}/decision", json=body)
    assert replay.status_code == 403 and code(replay) == "NOT_LEADER"


# ---------------------------------------------------------------- d: validate_paths


@pytest.mark.parametrize(
    "paths",
    [["src/link/file"], ["src/ok.py", "src/ok.py", "SRC/OK.PY"]],
    ids=["symlink_segment", "dupes_case"],
)
@pytest.mark.xfail(
    strict=True,
    reason="DEFECT?: validate_paths accepts symlink-style segments, duplicates and case variants (collab.py:115-130)",
)
def test_validate_paths_aliasing_shapes_unrejected(env, paths):
    """Invariant: aliasing path shapes (symlink segment, duplicate/case variants) are refused."""
    as_, _ = env
    lead_run(as_)
    r = as_("eng2").post(f"{P}/r1/approvals", json={**PROPOSAL, "paths": paths})
    assert r.status_code == 422 and code(r) == "BAD_PATHS"


@pytest.mark.parametrize(
    "paths",
    [["src/../secret"], ["/etc/passwd"], ["src\\evil"], ["src/ok\x00.txt"], [""], ["x" * 10000]],
    ids=["dotdot", "absolute", "windows_sep", "nul", "empty", "10k"],
)
def test_validate_paths_currently_rejects_the_documented_shapes(env, paths):
    """Invariant (current behavior): the six documented unsafe shapes get 422 BAD_PATHS."""
    as_, _ = env
    lead_run(as_)
    r = as_("eng2").post(f"{P}/r1/approvals", json={**PROPOSAL, "paths": paths})
    assert r.status_code == 422 and code(r) == "BAD_PATHS"


# ---------------------------------------------------------------- e: expiry boundary

T0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    "offset,expected",
    [(-1, "EXPIRED"), (0, "EXPIRED"), (1, None)],
    ids=["ttl_minus_1", "ttl_exact", "ttl_plus_1"],
)
def test_decision_expiry_boundary_with_frozen_clock(env, monkeypatch, offset, expected):
    """Invariant: a decision is accepted only while expires_at is strictly in the future."""
    as_, factory = env
    monkeypatch.setattr(collab, "db_now", lambda: T0)
    lead_run(as_)
    a = new_approval(as_)
    update(
        factory,
        "UPDATE high_impact_approvals SET expires_at = :x WHERE id = :i",
        x=T0 + timedelta(seconds=offset),
        i=a["id"],
    )
    r = decide(as_, a["id"], a["digest"])
    if expected is None:
        assert r.status_code == 200 and r.json()["state"] == "approved"
    else:
        assert r.status_code == 409 and code(r) == expected


# ---------------------------------------------------------------- f: leader change


def test_leader_change_between_request_and_decision(env):
    """Invariant: the current leader decides; a demoted leader's decision is refused."""
    as_, _ = env
    lead_run(as_)
    assert as_("boss").post(f"{P}/r1/join").status_code == 200
    approval = as_("boss").post(f"{P}/r1/approvals", json=PROPOSAL).json()
    h = as_("lead").post(f"{P}/r1/handoff", json={"toUserId": "eng2"}).json()["handoffId"]
    assert as_("eng2").post(f"{P}/r1/handoff/{h}", json={"accept": True}).status_code == 200
    assert decide(as_, approval["id"], approval["digest"], who="eng2").status_code == 200
    old = decide(as_, approval["id"], approval["digest"], who="lead")
    assert old.status_code == 403 and code(old) == "NOT_LEADER"
