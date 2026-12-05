"""Mission 10 node B1 — billing API tests (contract M10-C3 server side).

Self-contained by design (conftest.py is frozen): fixtures are local and the
router under test is mounted on a SCRATCH FastAPI app exactly like the wave9
invite suite and the A1 keys suite — app.py registration is ATLAS's merge step
and we must not touch that file. Sessions are seeded straight into the store
with contract-shaped token hashes so no login route is needed. Everything runs
offline on aiosqlite. The HARNESS_BILLING flag is flipped per test via
monkeypatch (the router reads os.environ per request by design).
"""

import sys
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import FastAPI
from harness_contracts import hash_token
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_identity.billing import BillingPlan, router
from harness_identity.models import (
    AgentRun,
    AuthSession,
    Base,
    CostLedger,
    Project,
    Team,
    TeamMember,
    User,
)

# --------------------------------------------------------------- fixtures


@pytest.fixture
async def billing_factory():
    engine = create_async_engine("sqlite+aiosqlite://")

    # M18-C2: the quota usage window is the ONE DB-clock definition —
    # date_trunc('month', now()) — so this mirror registers identical-
    # semantics user functions (same pattern as test_budget_atomic).
    def _register(dbapi_conn, _rec=None):
        dbapi_conn.create_function(
            "now", 0, lambda: datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
        )
        dbapi_conn.create_function(
            "date_trunc", 2, lambda unit, value: f"{str(value)[:7]}-01 00:00:00"
        )

    event.listen(engine.sync_engine, "connect", _register)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # M18-C2: cap resolution reads teams.budget_usd (migration 0007),
        # unmapped on the frozen Team model — applied additively here like a
        # real migrated schema.
        await conn.execute(text("ALTER TABLE teams ADD COLUMN budget_usd NUMERIC(12,6)"))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def billing_app(billing_factory, monkeypatch):
    """Scratch app exposing ONLY this node's router; state mirrors what
    make_app() sets that our handlers read: session_factory (+ optional
    stripe adapter injected per-test). Flag starts OFF."""
    monkeypatch.delenv("HARNESS_BILLING", raising=False)
    monkeypatch.delenv("STRIPE_API_KEY", raising=False)
    app = FastAPI()
    app.include_router(router)
    app.state.session_factory = billing_factory
    return app


@pytest.fixture
async def billing_client(billing_app):
    transport = ASGITransport(app=billing_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _seed_user(
    factory, email: str, *, role: str = "admin", team_id: str | None = None
) -> dict:
    """Create team/user/membership/session rows directly; return ids + bearer."""
    import secrets

    async with factory() as db:
        if team_id is None:
            team = Team(name=f"team-{email}")
            db.add(team)
            await db.flush()
            team_id = team.id
        user = User(email=email.lower(), name=email.split("@")[0])
        db.add(user)
        await db.flush()
        db.add(TeamMember(team_id=team_id, user_id=user.id, display_name=user.name, role=role))
        token = secrets.token_urlsafe(32)
        db.add(
            AuthSession(
                token_hash=hash_token(token),
                user_id=user.id,
                team_id=team_id,
                expires_at=datetime.now(UTC) + timedelta(days=1),
            )
        )
        await db.commit()
    return {"teamId": team_id, "userId": user.id, "token": token}


async def _seed_spend(
    factory, team_id: str, entries: list[tuple[float, int]]
) -> None:
    """cost_ledger rows routed through projects -> agent_runs for the team.

    Each entry is (cost_usd, hours_from_month_start): timestamps are anchored to
    THIS month's UTC start, so positive offsets ALWAYS land inside the current
    month and negative ones ALWAYS land before it — deterministic whatever day
    the suite runs on (a raw ``now - timedelta(days=N)`` put the 1-3-day rows
    into last month whenever the suite ran on the 1st-3rd).
    """
    async with factory() as db:
        project = Project(team_id=team_id, name="spend-proj")
        db.add(project)
        await db.flush()
        run = AgentRun(project_id=project.id, state="done")
        db.add(run)
        await db.flush()
        month_start = datetime.now(UTC).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        for i, (cost, hours_from_month_start) in enumerate(entries):
            db.add(
                CostLedger(
                    run_id=run.id,
                    agent_role="planner",
                    model=f"model-{i}",
                    input_tokens=10,
                    output_tokens=20,
                    cost_usd=cost,
                    latency_ms=5,
                    created_at=month_start + timedelta(hours=hours_from_month_start),
                )
            )
        await db.commit()


class _FakeStripe:
    """Injectable thin client satisfying the StripeClient protocol."""

    def __init__(self, payload: dict | None = None, boom: bool = False):
        self.payload = payload or {"plan": None, "monthlyBudgetUsd": 50.0, "usedUsd": 12.5}
        self.boom = boom
        self.calls: list[str] = []

    async def fetch_state(self, team_id: str) -> dict:
        self.calls.append(team_id)
        if self.boom:
            raise RuntimeError("stripe upstream 500")
        return dict(self.payload)


# ------------------------------------------------------------- flag off


async def test_flag_off_state_is_honest_200(billing_factory, billing_client):
    actor = await _seed_user(billing_factory, "off@x.com")
    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(actor["token"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body == {"enabled": False, "plan": None, "quota": None, "source": "flag-off"}
    # explicit falsy spellings stay off too
    for value in ("off", "", "none"):
        import os

        os.environ["HARNESS_BILLING"] = value
        try:
            r = await billing_client.get(
                "/api/v1/billing/state", headers=_bearer(actor["token"])
            )
            assert r.status_code == 200
            assert r.json()["enabled"] is False
            assert r.json()["source"] == "flag-off"
        finally:
            del os.environ["HARNESS_BILLING"]


# --------------------------------------------------------- enabled: local


async def test_enabled_local_state_quota_month_math(billing_factory, billing_client, monkeypatch):
    monkeypatch.setenv("HARNESS_BILLING", "local")
    actor = await _seed_user(billing_factory, "local@x.com")
    # 1.25 + 0.75 + 2.00 this month = 4.00; the 99.00 row is LAST month and
    # must NOT leak into the current-month quota. Offsets are hours from this
    # month's UTC start, so the in/out split holds on every calendar day.
    await _seed_spend(
        billing_factory, actor["teamId"], [(1.25, 5), (0.75, 96), (2.0, 24), (99.0, -72)]
    )

    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(actor["token"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] is True
    assert body["source"] == "local"
    assert body["plan"] == "free"  # no billing_plans row yet -> honest fallback
    assert body["quota"]["usedUsd"] == pytest.approx(4.0)
    assert body["quota"]["monthlyBudgetUsd"] == 0.0


async def test_enabled_local_zero_ledger_rows_quota_is_zero(
    billing_factory, billing_client, monkeypatch
):
    monkeypatch.setenv("HARNESS_BILLING", "local")
    actor = await _seed_user(billing_factory, "zero@x.com")

    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(actor["token"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] is True
    assert body["source"] == "local"
    assert body["plan"] == "free"
    assert body["quota"] == {"monthlyBudgetUsd": 0.0, "usedUsd": 0.0}


async def test_teams_budget_usd_0007_feeds_quota_max(billing_factory, billing_client, monkeypatch):
    """M18-C2 ONE budget truth: teams.budget_usd (migration 0007) participates
    in the SAME resolution every consumer uses — team override WINS over the
    plan row (previously this display took max(plan, team), a fourth
    disagreeing truth). The column ships with the fixture's migrated schema,
    so the test only sets its value."""
    monkeypatch.setenv("HARNESS_BILLING", "local")
    actor = await _seed_user(billing_factory, "cap@x.com")
    async with billing_factory() as db:
        await db.execute(
            text("UPDATE teams SET budget_usd = :b WHERE id = :t"),
            {"b": 25.5, "t": actor["teamId"]},
        )
        db.add(BillingPlan(team_id=actor["teamId"], plan="pro", monthly_budget_usd=10))
        await db.commit()

    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(actor["token"]))
    body = r.json()
    assert body["plan"] == "pro"
    # Resolution order: teams.budget_usd (25.5) > billing_plans (10).
    assert body["quota"]["monthlyBudgetUsd"] == pytest.approx(25.5)

    # A LOWER plan row under a NULL override resolves to the plan tier.
    async with billing_factory() as db:
        await db.execute(
            text("UPDATE teams SET budget_usd = NULL WHERE id = :t"),
            {"t": actor["teamId"]},
        )
        await db.execute(
            text("UPDATE billing_plans SET monthly_budget_usd = 12 WHERE team_id = :t"),
            {"t": actor["teamId"]},
        )
        await db.commit()
    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(actor["token"]))
    assert r.json()["quota"]["monthlyBudgetUsd"] == pytest.approx(12.0)


# ------------------------------------------------------------ PUT /plan


async def test_admin_changes_plan_engineer_forbidden(billing_factory, billing_client, monkeypatch):
    monkeypatch.setenv("HARNESS_BILLING", "local")
    admin = await _seed_user(billing_factory, "adm@x.com", role="admin")
    engineer = await _seed_user(
        billing_factory, "eng@x.com", role="engineer", team_id=admin["teamId"]
    )
    viewer = await _seed_user(
        billing_factory, "vw@x.com", role="viewer", team_id=admin["teamId"]
    )

    # engineer CANNOT change the plan (admin-only gate, contract envelope)
    r = await billing_client.put(
        "/api/v1/billing/plan", json={"plan": "pro"}, headers=_bearer(engineer["token"])
    )
    assert r.status_code == 403, r.text
    assert r.json()["detail"]["error"]["code"] == "FORBIDDEN"

    # viewer/guest likewise cannot
    r = await billing_client.put(
        "/api/v1/billing/plan", json={"plan": "pro"}, headers=_bearer(viewer["token"])
    )
    assert r.status_code == 403, r.text

    # nothing was written by the denied callers
    async with billing_factory() as db:
        assert (await db.execute(select(BillingPlan))).scalars().all() == []

    # admin CAN change the plan -> updated state shape comes back
    r = await billing_client.put(
        "/api/v1/billing/plan", json={"plan": "pro"}, headers=_bearer(admin["token"])
    )
    assert r.status_code == 200, r.text
    body = r.json()
    # M22-M2: the state payload grew the tierCaps block (additive).
    assert set(body) == {"enabled", "plan", "quota", "source", "tierCaps", "limits"}
    assert body == {
        "enabled": True,
        "plan": "pro",
        "quota": {"monthlyBudgetUsd": 0.0, "usedUsd": 0.0},
        "source": "local",
        "limits": {
            "teamId": admin["teamId"],
            "monthlyBudgetUsd": 0.0,
            "maxConcurrentRuns": 4,
            "budgetAlertPercent": 80.0,
            "concurrentRunsOverride": None,
            "budgetAlertPercentOverride": None,
            "canManage": True,
        },
        # M22-M2 tier facts ride along with every state read.
        "tierCaps": {
            "tier": "pro",
            "runsPerDay": None,
            "contextIndexMaxChunks": None,
            "seatLimit": 5,
            "auditRetentionDays": 30,
            "upgradeTo": "team",
        },
    }

    # second PUT UPSERTS (never a duplicate row per team)
    r = await billing_client.put(
        "/api/v1/billing/plan", json={"plan": "team"}, headers=_bearer(admin["token"])
    )
    assert r.status_code == 200, r.text
    assert r.json()["plan"] == "team"
    async with billing_factory() as db:
        rows = (await db.execute(select(BillingPlan))).scalars().all()
        assert len(rows) == 1
        assert rows[0].plan == "team"

    # state endpoint now reflects the persisted tier
    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(admin["token"]))
    assert r.json()["plan"] == "team"


async def test_team_limits_are_admin_only_and_audited(billing_factory, billing_client):
    from harness_identity.models import AuditLog

    admin = await _seed_user(billing_factory, "limits-admin@example.test", role="admin")
    engineer = await _seed_user(
        billing_factory, "limits-engineer@example.test", role="engineer", team_id=admin["teamId"]
    )
    denied = await billing_client.put(
        "/api/v1/billing/plan",
        json={"monthlyBudgetUsd": 18.25, "maxConcurrentRuns": 2, "budgetAlertPercent": 65},
        headers=_bearer(engineer["token"]),
    )
    assert denied.status_code == 403
    response = await billing_client.put(
        "/api/v1/billing/plan",
        json={"monthlyBudgetUsd": 18.25, "maxConcurrentRuns": 2, "budgetAlertPercent": 65},
        headers=_bearer(admin["token"]),
    )
    assert response.status_code == 200, response.text
    assert response.json()["limits"]["monthlyBudgetUsd"] == 18.25
    assert response.json()["limits"]["maxConcurrentRuns"] == 2
    assert response.json()["limits"]["budgetAlertPercent"] == 65
    async with billing_factory() as db:
        entry = (
            await db.execute(
                select(AuditLog).where(AuditLog.action == "billing.limits_changed")
            )
        ).scalar_one()
        assert entry.detail["before"]["monthlyBudgetUsd"] == 0
        assert entry.detail["after"] == {
            "monthlyBudgetUsd": 18.25,
            "maxConcurrentRuns": 2,
            "budgetAlertPercent": 65.0,
        }


def test_governance_and_billing_limits_migration_is_additive():
    from pathlib import Path

    sql = (
        Path(__file__).resolve().parents[1]
        / "migrations"
        / "0052_governance_and_billing_limits.sql"
    ).read_text()
    assert "ADD COLUMN execution_disabled BOOLEAN NOT NULL DEFAULT FALSE" in sql
    assert "ADD COLUMN concurrent_runs_override INTEGER" in sql
    assert "ADD COLUMN budget_warn_pct_override NUMERIC(5,2)" in sql
async def test_put_plan_validation_and_auth(billing_factory, billing_client, monkeypatch):
    monkeypatch.setenv("HARNESS_BILLING", "local")
    admin = await _seed_user(billing_factory, "val@x.com", role="admin")

    # unknown tier dies at validation (Literal contract M10-C3)
    r = await billing_client.put(
        "/api/v1/billing/plan", json={"plan": "enterprise"}, headers=_bearer(admin["token"])
    )
    assert r.status_code == 422, r.text

    # bearer contract per api-conventions.md
    r = await billing_client.get("/api/v1/billing/state")
    assert r.status_code == 401
    r = await billing_client.put("/api/v1/billing/plan", json={"plan": "free"})
    assert r.status_code == 401


# ------------------------------------------------------ stripe behind flag


async def test_stripe_source_only_with_key_and_injected_adapter(
    billing_factory, billing_client, billing_app, monkeypatch
):
    monkeypatch.setenv("HARNESS_BILLING", "stripe")
    monkeypatch.setenv("STRIPE_API_KEY", "sk_test_fake_not_real")
    fake = _FakeStripe()
    billing_app.state.stripe_client = fake
    actor = await _seed_user(billing_factory, "st@x.com")

    r = await billing_client.get("/api/v1/billing/state", headers=_bearer(actor["token"]))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["enabled"] is True
    assert body["source"] == "stripe"
    assert body["plan"] == "free"  # adapter returned None plan -> free fallback
    assert body["quota"] == {"monthlyBudgetUsd": 50.0, "usedUsd": 12.5}
    assert fake.calls == [actor["teamId"]]


async def test_stripe_flag_without_key_or_adapter_stays_local(
    billing_factory, billing_client, billing_app, monkeypatch
):
    actor = await _seed_user(billing_factory, "st2@x.com")
    hdrs = _bearer(actor["token"])

    # flag=stripe but NO key -> local numbers, never an import attempt
    monkeypatch.setenv("HARNESS_BILLING", "stripe")
    monkeypatch.delenv("STRIPE_API_KEY", raising=False)
    r = await billing_client.get("/api/v1/billing/state", headers=hdrs)
    assert r.json()["source"] == "local"

    # key present but NO injected adapter -> degrade to local, not 500
    monkeypatch.setenv("STRIPE_API_KEY", "sk_test_fake_not_real")
    r = await billing_client.get("/api/v1/billing/state", headers=hdrs)
    assert r.json()["source"] == "local"

    # key + adapter that RAISES -> degrade to local with real DB numbers
    billing_app.state.stripe_client = _FakeStripe(boom=True)
    r = await billing_client.get("/api/v1/billing/state", headers=hdrs)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["source"] == "local"
    assert body["quota"]["usedUsd"] == 0.0


async def test_stripe_package_never_imported():
    """Hard mission rule: zero new installs; the adapter is an interface."""
    assert "stripe" not in sys.modules


# ------------------------------------------------- schema/migration parity


def test_billing_model_matches_frozen_migration_shape():
    cols = BillingPlan.__table__.columns
    # M22-M2 (migration 0031): nullable per-team cap override columns joined.
    assert set(cols.keys()) == {
        "id",
        "team_id",
        "plan",
        "monthly_budget_usd",
        "runs_per_day_override",
        "context_index_max_chunks_override",
        "concurrent_runs_override",
        "budget_warn_pct_override",
        "updated_at",
    }
    assert cols["id"].primary_key
    assert cols["id"].type.length == 36  # type: ignore[attr-defined]
    assert cols["team_id"].type.length == 36  # type: ignore[attr-defined]
    assert cols["team_id"].unique is True  # UNIQUE per-team (uq_billing_plans_team_id)
    assert cols["plan"].type.length == 30  # type: ignore[attr-defined]
    assert cols["monthly_budget_usd"].type.precision == 12  # type: ignore[attr-defined]
    # H-023 / migration 0020 widened money columns from NUMERIC(12,2) to
    # NUMERIC(12,6) — exact base-10 money, float drift dies here.
    assert cols["monthly_budget_usd"].type.scale == 6  # type: ignore[attr-defined]
    fks = list(cols["team_id"].foreign_keys)
    assert len(fks) == 1 and fks[0].column.table.name == "teams"


def test_migration_sql_style_matches_siblings():
    from pathlib import Path

    sql_path = Path(__file__).resolve().parents[1] / "migrations" / "0010_billing_plans.sql"
    sql = sql_path.read_text()
    # sibling style: leading -- comment header, additive CREATE TABLE block
    assert sql.lstrip().startswith("--")
    assert "CREATE TABLE billing_plans (" in sql
    assert "\tid VARCHAR(36) NOT NULL," in sql
    assert "\tteam_id VARCHAR(36) NOT NULL," in sql
    assert "\tplan VARCHAR(30) NOT NULL," in sql
    assert "\tmonthly_budget_usd NUMERIC(12,2) DEFAULT 0 NOT NULL," in sql
    assert "\tupdated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL," in sql
    assert "\tPRIMARY KEY (id)," in sql
    assert "\tCHECK (plan IN ('free', 'pro', 'team'))," in sql
    assert "\tFOREIGN KEY(team_id) REFERENCES teams (id)" in sql
    assert "CREATE UNIQUE INDEX uq_billing_plans_team_id ON billing_plans (team_id);" in sql


# ------------------------------------------------- part 57.002/.007: org usage (2026-11-29)


async def _org_schema(factory) -> None:
    import re
    from pathlib import Path

    sql = (Path(__file__).parents[1] / "migrations" / "0038_organizations.sql").read_text()
    async with factory() as db:
        for stmt in filter(str.strip, re.sub(r"--[^\n]*", "", sql).split(";")):
            await db.execute(text(stmt))
        await db.execute(text("ALTER TABLE projects ADD COLUMN workspace_id VARCHAR(36)"))
        await db.execute(text("INSERT INTO organizations (id, name, slug, created_at)"
                              " VALUES ('org-1', 'O', 'o', CURRENT_TIMESTAMP)"))
        await db.commit()


async def _join_org(factory, user: dict, role: str | None, *, team_in_org: bool = True) -> None:
    async with factory() as db:
        if team_in_org:
            await db.execute(text("UPDATE teams SET org_id = 'org-1' WHERE id = :t"), {"t": user["teamId"]})
        if role:
            await db.execute(text("INSERT INTO org_members (org_id, user_id, role, created_at)"
                                  " VALUES ('org-1', :u, :r, CURRENT_TIMESTAMP)"),
                             {"u": user["userId"], "r": role})
        await db.commit()


async def test_org_usage_breaks_spend_down_for_billing_managers_only(billing_factory, billing_client):
    await _org_schema(billing_factory)
    owner = await _seed_user(billing_factory, "owner@o.io")
    bill = await _seed_user(billing_factory, "bill@o.io", role="engineer")
    member = await _seed_user(billing_factory, "member@o.io")      # team admin, plain org member
    outsider = await _seed_user(billing_factory, "out@x.io")       # team outside the org
    await _join_org(billing_factory, owner, "owner")
    await _join_org(billing_factory, bill, "billing_admin")
    await _join_org(billing_factory, member, "member")
    await _join_org(billing_factory, outsider, None, team_in_org=False)
    await _seed_spend(billing_factory, owner["teamId"], [(1.25, 1), (0.75, 2), (9.0, -2)])  # -2h = last month
    await _seed_spend(billing_factory, bill["teamId"], [(0.5, 3)])
    await _seed_spend(billing_factory, outsider["teamId"], [(100.0, 1)])
    async with billing_factory() as db:
        await db.execute(text("UPDATE projects SET workspace_id = 'ws-1' WHERE team_id = :t"),
                         {"t": owner["teamId"]})
        await db.commit()

    for who in (owner, bill):
        r = await billing_client.get("/api/v1/orgs/org-1/usage", headers=_bearer(who["token"]))
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["totalUsd"] == 2.5  # this month, this org only: not last month's 9, not the outsider's 100
        assert [(t["teamId"], t["usd"]) for t in body["byTeam"]] == [
            (owner["teamId"], 2.0), (bill["teamId"], 0.5)]
        assert {w["workspaceId"]: w["usd"] for w in body["byWorkspace"]} == {"ws-1": 2.0, None: 0.5}
        assert body["byAgentRole"] == [{"agentRole": "planner", "usd": 2.5}]
        assert body["runCount"] == 2 and body["topRuns"][0]["usd"] == 2.0

    for who in (member, outsider):  # plain member and non-member: the same 404
        r = await billing_client.get("/api/v1/orgs/org-1/usage", headers=_bearer(who["token"]))
        assert r.status_code == 404 and r.json()["detail"]["error"]["code"] == "NOT_FOUND"
    r = await billing_client.get("/api/v1/orgs/nope/usage", headers=_bearer(owner["token"]))
    assert r.status_code == 404


async def test_billing_permission_is_separate_from_run_permission(billing_factory, billing_client):
    """Part 57.008 (2026-11-29): in an org team, billing follows the org billing role, not the team
    role. A billing admin who is only a team viewer can set limits yet holds no run permission; a team
    admin who is a plain org member can run work yet cannot touch billing."""
    from harness_contracts import Principal, Role, can

    await _org_schema(billing_factory)
    bill = await _seed_user(billing_factory, "sep-bill@o.io", role="viewer")
    lead = await _seed_user(billing_factory, "sep-lead@o.io", role="admin", team_id=bill["teamId"])
    await _join_org(billing_factory, bill, "billing_admin")
    await _join_org(billing_factory, lead, "member")
    body = {"monthlyBudgetUsd": 30.0, "maxConcurrentRuns": 1, "budgetAlertPercent": 70}
    r = await billing_client.put("/api/v1/billing/plan", json=body, headers=_bearer(bill["token"]))
    assert r.status_code == 200, r.text
    r = await billing_client.put("/api/v1/billing/plan", json=body, headers=_bearer(lead["token"]))
    assert r.status_code == 403
    viewer = Principal(userId=bill["userId"], teamId=bill["teamId"], role=Role.VIEWER)
    admin = Principal(userId=lead["userId"], teamId=lead["teamId"], role=Role.ADMIN)
    assert not can(viewer, "run") and can(admin, "run")
