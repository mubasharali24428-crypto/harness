"""Batch 12 Q4 draft: the deployed per-IP rate limiter, run locally with no docker.

The app is the REAL orchestrator router (collab routes) with the limiter installed exactly as
deploy/runners/services.py:462-467 does:
    install_orchestrator_rate_limit(app, session_factory=factory,
        routes=(*DEFAULT_PROTECTED_ROUTES, *MUTATION_ROUTE_LIMITS),
        route_limits={**ORCHESTRATOR_ROUTE_LIMITS, **MUTATION_ROUTE_LIMITS})
The counter table is the real migration 0011 `rate_buckets` on SQLite. The window clock is frozen
(`current_window` and the module's `time`) so no test depends on the wall-clock minute.
A tiny outermost ASGI shim copies the `X-Test-Peer` header into `scope["client"]`, which stands in
for the socket peer address. Pins CURRENT behaviour; no production change.
"""

import asyncio
import types
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from harness_contracts import ratelimit as rl
from harness_contracts.ratelimit import DEFAULT_PROTECTED_ROUTES
from harness_contracts.roles import Principal
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_orchestrator import api as orch_api
from harness_orchestrator.api import get_principal
from harness_orchestrator.api import router as orch_router
from harness_orchestrator.delivery import MUTATION_ROUTE_LIMITS
from harness_orchestrator.ratelimit_hooks import ORCHESTRATOR_ROUTE_LIMITS, install_orchestrator_rate_limit
from harness_orchestrator.service import OrchestratorService
from tests.unit.test_collab_backend import DDL, PROPOSAL, USERS, Bus, P

EPOCH = 1_900_000_000 - (1_900_000_000 % 60)  # an exact minute boundary
MIG = Path(rl.__file__).resolve().parents[3] / "section1" / "migrations" / "0011_x.sql"


def _mig_statements():
    files = sorted((MIG.parent).glob("0011*.sql"))
    body = "\n".join(ln for ln in files[0].read_text().splitlines() if not ln.lstrip().startswith("--"))
    return [s for s in body.split(";") if s.strip()]


class Clock:
    def __init__(self):
        self.now = EPOCH + 5


@pytest.fixture()
def rig(tmp_path, monkeypatch):
    monkeypatch.delenv("HARNESS_AUTHZ_TEST_MODE", raising=False)
    monkeypatch.delenv("HARNESS_PILOT_TEAMS", raising=False)
    clock = Clock()
    monkeypatch.setattr(rl, "current_window",
                        lambda window_seconds, now_epoch=None: (int(clock.now // window_seconds),
                                                               (clock.now // window_seconds) * window_seconds))
    monkeypatch.setattr(rl, "time", types.SimpleNamespace(time=lambda: clock.now))
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/rl.db")

    async def setup():
        async with engine.begin() as conn:
            for d in (*DDL, *_mig_statements()):
                await conn.execute(text(d))
            await conn.execute(text("INSERT INTO projects (id, team_id) VALUES ('p', 'team-a')"))
            await conn.execute(text("INSERT INTO agent_runs (id, project_id) VALUES ('r1','p'), ('r2','p')"))
            for u, (t, role) in USERS.items():
                await conn.execute(text("INSERT INTO team_members (id, team_id, user_id, role)"
                                        " VALUES (:i, :t, :u, :r)"),
                                   {"i": f"m-{u}", "t": t, "u": u, "r": role.value})

    asyncio.run(setup())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    service = OrchestratorService(session_factory=factory, bus=Bus())
    monkeypatch.setattr(orch_api, "_service", service)

    def build(limiter_factory):
        app = FastAPI()
        app.include_router(orch_router)
        who = {"u": "lead"}
        app.dependency_overrides[get_principal] = lambda: Principal(
            userId=who["u"], teamId=USERS[who["u"]][0], role=USERS[who["u"]][1])
        install_orchestrator_rate_limit(
            app, session_factory=limiter_factory,
            routes=(*DEFAULT_PROTECTED_ROUTES, *MUTATION_ROUTE_LIMITS),
            route_limits={**ORCHESTRATOR_ROUTE_LIMITS, **MUTATION_ROUTE_LIMITS})

        class Shim:  # outermost: the socket peer address
            def __init__(self, inner):
                self.inner = inner

            async def __call__(self, scope, receive, send):
                if scope["type"] == "http":
                    peer = dict(scope["headers"]).get(b"x-test-peer", b"203.0.113.9").decode()
                    scope = {**scope, "client": (peer, 40000)}
                await self.inner(scope, receive, send)

        app.add_middleware(Shim)
        return app, who

    app, who = build(factory)

    def call(method, path, user="lead", peer="203.0.113.9", xff=None, json=None):
        who["u"] = user
        h = {"x-test-peer": peer}
        if xff:
            h["x-forwarded-for"] = xff
        return client.request(method, path, headers=h, json=json)

    client = TestClient(app)
    call.clock, call.factory, call.build, call.who = clock, factory, build, who
    yield call
    asyncio.run(engine.dispose())


def code(r):
    return r.json().get("error", {}).get("code") or r.json().get("detail", {}).get("error", {}).get("code")


def buckets(factory):
    async def go():
        async with factory() as db:
            return {r[0]: r[1] for r in (await db.execute(text("SELECT bucket_key, count FROM rate_buckets"))).all()}

    return asyncio.run(go())


# ---------------------------------------------------------------- budgets and boundaries

@pytest.mark.parametrize("tail,budget", [("/leader", 60), ("/handoff", 60), ("/redirect", 120)],
                         ids=["leader_60", "handoff_60", "redirect_120"])
def test_budget_boundary_is_exact_per_template(rig, tail, budget):
    """Request number `budget` passes the limiter; number budget+1 is a 429 RATE_LIMITED with Retry-After."""
    body = {"toUserId": "eng2"} if tail == "/handoff" else ({"kind": "guidance", "content": "x"} if tail == "/redirect" else None)
    for i in range(budget):
        r = rig("POST", f"{P}/r1{tail}", json=body)
        assert r.status_code != 429, (i, r.status_code)
    r = rig("POST", f"{P}/r1{tail}", json=body)
    assert r.status_code == 429 and code(r) == "RATE_LIMITED"
    assert r.headers["retry-after"] == "55"  # clock frozen 5 s into the window: 60 - 5


def test_budget_is_shared_across_run_ids_because_the_key_is_the_template(rig):
    """30 requests on r1 plus 31 on r2 exhaust one 60/min budget; the key has no run id."""
    for _ in range(30):
        assert rig("POST", f"{P}/r1/leader").status_code != 429
    for _ in range(30):
        assert rig("POST", f"{P}/r2/leader").status_code != 429
    assert rig("POST", f"{P}/r2/leader").status_code == 429
    assert set(buckets(rig.factory)) == {"203.0.113.9|" + "/api/v1/orchestrator/runs/{runId}/leader"}


def test_budget_is_shared_by_every_user_behind_one_ip(rig):
    """The key has no user id: two different users from one address draw on one budget."""
    for i in range(60):
        assert rig("POST", f"{P}/r1/leader", user="lead" if i % 2 else "eng2").status_code != 429
    assert rig("POST", f"{P}/r1/leader", user="boss").status_code == 429


def test_a_second_address_has_its_own_budget(rig):
    """Exhausting one address does not touch another."""
    for _ in range(60):
        rig("POST", f"{P}/r1/leader", peer="198.51.100.1")
    assert rig("POST", f"{P}/r1/leader", peer="198.51.100.1").status_code == 429
    assert rig("POST", f"{P}/r1/leader", peer="198.51.100.2").status_code != 429


def test_window_rollover_resets_the_budget(rig):
    """A request in the next fixed window starts again at 1."""
    for _ in range(61):
        rig("POST", f"{P}/r1/leader")
    assert rig("POST", f"{P}/r1/leader").status_code == 429
    rig.clock.now += 60
    assert rig("POST", f"{P}/r1/leader").status_code != 429


# ---------------------------------------------------------------- what is NOT limited

def test_polling_the_approval_list_is_never_limited(rig):
    """GET /approvals is not a protected route: 150 polls in one window all pass."""
    assert rig("POST", f"{P}/r1/leader").status_code == 200
    assert all(rig("GET", f"{P}/r1/approvals").status_code == 200 for _ in range(150))
    assert not [k for k in buckets(rig.factory) if k.endswith("/approvals")]


def test_posting_approvals_is_not_rate_limited_by_the_ip_limiter(rig):
    """delivery.py:203-205 leaves POST /approvals out on purpose (it shares a path with the poll):
    130 POSTs in one window create no bucket and none is a 429."""
    assert rig("POST", f"{P}/r1/leader").status_code == 200
    assert rig("POST", f"{P}/r1/join", user="eng2").status_code in (200, 201)
    codes = [rig("POST", f"{P}/r1/approvals", user="eng2", json=PROPOSAL).status_code for _ in range(130)]
    assert 429 not in codes
    assert not [k for k in buckets(rig.factory) if k.endswith("/approvals")]


@pytest.mark.parametrize("tail", ["/participation/observe", "/presence/heartbeat", "/comments"],
                         ids=["participation", "presence", "discussion"])
def test_other_multiplayer_families_have_no_limiter_entry(rig, tail):
    """Participation, presence and discussion paths are not in the protected set (no bucket is ever written)."""
    for _ in range(80):
        rig("POST", f"{P}/r1{tail}", json={})
    assert buckets(rig.factory) == {}


# ---------------------------------------------------------------- who the limiter thinks the client is

def test_a_public_peer_cannot_steer_its_key_with_x_forwarded_for(rig):
    """From a public peer address, X-Forwarded-For is ignored: varying it does not create new budgets."""
    for i in range(60):
        rig("POST", f"{P}/r1/leader", peer="198.51.100.7", xff=f"9.9.9.{i}")
    assert rig("POST", f"{P}/r1/leader", peer="198.51.100.7", xff="9.9.9.250").status_code == 429


def test_a_private_range_peer_can_choose_its_key_with_x_forwarded_for(rig):
    """DEFAULT_TRUSTED_PROXY_CIDRS (ratelimit.py:312-321) includes loopback and RFC1918, so a peer in
    those ranges is treated as a proxy and the rightmost untrusted XFF entry becomes the key: a client
    on a private network can spend a fresh budget per header value."""
    for i in range(60):
        rig("POST", f"{P}/r1/leader", peer="10.1.2.3", xff="203.0.113.50")
    assert rig("POST", f"{P}/r1/leader", peer="10.1.2.3", xff="203.0.113.50").status_code == 429
    assert rig("POST", f"{P}/r1/leader", peer="10.1.2.3", xff="203.0.113.51").status_code != 429
    keys = set(buckets(rig.factory))
    assert any(k.startswith("203.0.113.50|") for k in keys) and any(k.startswith("203.0.113.51|") for k in keys)


def test_trusted_hops_in_the_chain_are_skipped_to_the_first_untrusted_entry(rig):
    """Chain '198.51.100.20, 10.0.0.9' from a 10.x peer keys on 198.51.100.20 (right to left, first untrusted)."""
    rig("POST", f"{P}/r1/leader", peer="10.1.2.3", xff="1.1.1.1, 198.51.100.20, 10.0.0.9")
    assert [k.split("|")[0] for k in buckets(rig.factory)] == ["198.51.100.20"]


def test_ipv6_peers_in_one_64_block_share_one_budget(rig):
    """IPv6 is collapsed to its /64 (normalize_client_ip), so rotating inside a block gains nothing."""
    for i in range(60):
        rig("POST", f"{P}/r1/leader", peer=f"2001:db8:0:1::{i + 1:x}")
    assert rig("POST", f"{P}/r1/leader", peer="2001:db8:0:1::ffff").status_code == 429
    assert rig("POST", f"{P}/r1/leader", peer="2001:db8:0:2::1").status_code != 429


def test_unparseable_peer_still_gets_one_shared_bucket(rig):
    """A peer string that is not an IP is keyed verbatim (here 'unknown'); all such callers share it."""
    for _ in range(60):
        rig("POST", f"{P}/r1/leader", peer="unknown")
    assert rig("POST", f"{P}/r1/leader", peer="unknown").status_code == 429


# ---------------------------------------------------------------- failure posture

def test_a_broken_counter_store_fails_open(tmp_path, monkeypatch, rig):
    """If the counter store raises, every request is allowed (documented availability posture)."""
    class Broken:
        def __call__(self):
            raise RuntimeError("store down")

    app, who = rig.build(Broken())
    c = TestClient(app)
    codes = [c.post(f"{P}/r1/leader", headers={"x-test-peer": "198.51.100.77"}).status_code for _ in range(70)]
    assert 429 not in codes


def test_trusted_proxy_env_var_has_no_effect_on_the_orchestrator_limiter(rig, monkeypatch):
    """HARNESS_TRUSTED_PROXY_CIDRS is read only by section1's settings (config.py:32); the
    orchestrator install (deploy/runners/services.py:462-467) passes no CIDRs and the shared middleware
    never reads the variable, so setting it does not narrow the default trusted ranges."""
    monkeypatch.setenv("HARNESS_TRUSTED_PROXY_CIDRS", '["198.51.100.0/24"]')
    rig("POST", f"{P}/r1/leader", peer="10.1.2.3", xff="203.0.113.77")
    assert [k.split("|")[0] for k in buckets(rig.factory)] == ["203.0.113.77"]
