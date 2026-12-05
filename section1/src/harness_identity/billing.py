"""Mission 10 node B1 — billing API behind the HARNESS_BILLING flag.

Server side of contract M10-C3. Own router module so nothing else has to touch
app.py this mission: exposes `router` (same prefix convention as invites.py /
api_keys.py) and ATLAS registers it at merge with `app.include_router(router)`.

Contract M10-C3:
- GET /api/v1/billing/state ->
  {enabled, plan, quota: {monthlyBudgetUsd, usedUsd}, source}
- PUT /api/v1/billing/plan body {plan} admin-only -> updated state

Flag semantics (read PER REQUEST via os.environ so operators flip it with a
restart-free env change and tests can monkeypatch it):
- unset / empty / "off" / "none" => honest disabled state, HTTP 200,
  {enabled: false, plan: null, quota: null, source: "flag-off"}.
- any other value => enabled. Source resolution:
  * "stripe" only when HARNESS_BILLING=stripe AND STRIPE_API_KEY present AND an
    adapter was injected at app.state.stripe_client. The adapter satisfies the
    StripeClient Protocol below — a THIN CLIENT INTERFACE. The real `stripe`
    package is NEVER imported here (no new installs, hard mission rule); the
    concrete adapter is wired by whoever deploys behind the flag.
  * otherwise "local": plan persisted in billing_plans (migration 0010),
    usedUsd = SUM(cost_ledger.cost_usd) for the caller's team THIS calendar
    month joined projects -> agent_runs (READ-only against frozen tables).
  * a missing or failing adapter degrades to "local" rather than erroring —
    availability over strictness (same posture as the wave9 rate-limit node).

Quota math (local, M18-C2 ONE budget truth): the displayed cap is the SAME
resolution every other consumer uses — contracts.budget.resolve_cap:
teams.budget_usd > billing_plans.monthly_budget_usd > env
HARNESS_TEAM_BUDGET_USD > unlimited-explicit. (This display previously used
max(plan, team) — a fourth disagreeing truth.) The usage window is the ONE
month definition: DB-clock date_trunc('month', now()) via MONTH_WINDOW_SQL,
not an app-computed month start.

PUT stores the plan row LOCALLY even in stripe mode (the local row stays the
system of record until a provider-sync wiring lands); admin-only via the
contract Role.ADMIN gate — engineers/viewers/guests get 403 in the frozen
error_body() envelope.
"""

import os
from datetime import UTC, datetime
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Annotated, Any, Literal, Protocol

import harness_contracts
from fastapi import APIRouter, Depends, HTTPException, Request
from harness_contracts import (
    DEGRADED_FLAG_WIRE,
    MONTH_WINDOW_SQL,
    Principal,
    Role,
    error_body,
    resolve_cap,
    tier_caps,
)
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, func, select, text
from sqlalchemy.orm import Mapped, mapped_column

from .audit_emit import emit_billing_plan_changed
from .auth import get_principal
from .models import Base, uid

router = APIRouter(prefix="/api/v1")

# M22-M2: PLAN_TIERS stops being a bare string tuple — the canonical ladder
# (plus caps, defaults and the upgrade-CTA wire) lives in the frozen contracts
# package; this re-export keeps Mission-10-era imports working unchanged.
PLAN_TIERS = harness_contracts.PLAN_TIERS

# app.state key holding the injected thin client (StripeClient protocol).
_STRIPE_CLIENT_ATTR = "stripe_client"


class BillingPlan(Base):
    """Mirror of migration 0010_billing_plans.sql.

    Lives HERE (not models.py) because file ownership gives this node only
    billing.py; the class registers on the shared declarative Base so scratch
    test apps pick it up via Base.metadata.create_all.
    """

    __tablename__ = "billing_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    # M15-D1 sweep (W5-C2): plan dies with its team.
    team_id: Mapped[str] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    plan: Mapped[str] = mapped_column(String(30), nullable=False)
    # H-023: NUMERIC(12,6) per migration 0020 (was 12,2). Python side carries
    # exact Decimal; SQLAlchemy converts on the way in/out.
    monthly_budget_usd: Mapped[Decimal] = mapped_column(
        Numeric(12, 6), nullable=False, default=Decimal("0")
    )
    # M22-M2: per-team CAP overrides (migration 0031). NULL = inherit the
    # tier default from harness_contracts.tiers — the column is a tuning
    # knob, never a second source of the published defaults.
    runs_per_day_override: Mapped[int | None] = mapped_column(
        "runs_per_day_override", Integer, nullable=True, default=None
    )
    context_index_max_chunks_override: Mapped[int | None] = mapped_column(
        "context_index_max_chunks_override", Integer, nullable=True, default=None
    )
    concurrent_runs_override: Mapped[int | None] = mapped_column(
        Integer, nullable=True, default=None
    )
    budget_warn_pct_override: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True, default=None
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class StripeClient(Protocol):
    """Thin-client interface for a real Stripe integration.

    Implementations are injected at app.state.stripe_client by deployment
    wiring; this module NEVER imports the stripe package. fetch_state returns
    camelCase quota fields per contract M10-C3.
    """

    async def fetch_state(self, team_id: str) -> dict:
        """Return {plan: str | None, monthlyBudgetUsd: float, usedUsd: float}.

        Values are JSON numbers per contract M10-C3 (wire format unchanged);
        internal money math below stays in exact Decimal (H-023).
        """
        ...  # pragma: no cover - interface only


def _billing_mode() -> str | None:
    """Normalized HARNESS_BILLING flag value, or None when effectively off."""
    raw = os.environ.get("HARNESS_BILLING")
    if raw is None:
        return None
    value = raw.strip().lower()
    if value in ("", "off", "none"):
        return None
    return value


def _resolve_stripe_adapter(request: Request) -> StripeClient | None:
    """The injected adapter only when flag=stripe AND a key is configured."""
    if _billing_mode() != "stripe":
        return None
    if not os.environ.get("STRIPE_API_KEY"):
        return None
    return getattr(request.app.state, _STRIPE_CLIENT_ATTR, None)


def _month_start_utc() -> datetime:
    """DEPRECATED app-clock helper kept only for backwards-compatible imports.

    M18-C2: quota math no longer uses it — the usage window is the ONE
    definition (MONTH_WINDOW_SQL, DB clock). Retained because external
    callers/tests imported it before the unification; do not use in new code.
    """
    now = datetime.now(UTC)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _used_this_month_stmt(team_id: str):
    """SUM(cost_ledger.cost_usd) for the team THIS month, READ-only join
    across the frozen tables cost_ledger -> agent_runs -> projects.

    M18-C2: the window is the ONE month definition — the literal DB-clock
    ``created_at >= date_trunc('month', now())`` fragment from
    contracts.MONTH_WINDOW_SQL is spliced in verbatim (a drift between this
    file and the contract fails the parity test instead of shipping a second
    window). SUM runs in SQL over NUMERIC(12,6) — exact base-10 aggregation
    (H-023); COALESCEs to exact Decimal zero, never a float.
    """
    return text(
        "SELECT COALESCE(SUM(l.cost_usd), 0) AS used_usd "
        "FROM cost_ledger l "
        "JOIN agent_runs r ON r.id = l.run_id "
        "JOIN projects p ON p.id = r.project_id "
        f"WHERE p.team_id = :team_id AND l.{MONTH_WINDOW_SQL}"
    ).bindparams(team_id=team_id)


def _money_wire(value) -> float:
    """Exact Decimal -> JSON number for the M10-C3 wire (format unchanged)."""
    dec = value if isinstance(value, Decimal) else Decimal(str(value or 0))
    return float(dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


async def _quota_payload(session_factory, team_id: str) -> dict:
    """Quota block from the ONE budget truth (M18-C2).

    The displayed cap is contracts.budget.resolve_cap's answer — teams
    override > plan row > env default > explicit unlimited — never the old
    ``max(plan, team)`` heuristic. When the money store cannot be consulted
    the payload degrades HONESTLY: zeros plus the contract
    ``degraded: true`` flag (DEGRADED_FLAG_WIRE), so operators see
    degradation instead of fabricated numbers. Availability-over-strictness
    still holds for the DISPLAY path (200 + flag, not a 500); the ENFORCEMENT
    paths fail closed in their own modules.
    """
    degraded = False
    try:
        async with session_factory() as db:
            plan_row = (
                await db.execute(select(BillingPlan).where(BillingPlan.team_id == team_id))
            ).scalar_one_or_none()
            used_usd = (await db.execute(_used_this_month_stmt(team_id))).scalar_one()
            override_row = (
                await db.execute(
                    text("SELECT budget_usd FROM teams WHERE id = :team_id"),
                    {"team_id": team_id},
                )
            ).first()
    except Exception:  # noqa: BLE001 — display degrades with an honest flag
        degraded = True
        return {
            "monthlyBudgetUsd": 0.0,
            "usedUsd": 0.0,
            DEGRADED_FLAG_WIRE: True,
        }

    resolved = resolve_cap(
        getattr(override_row, "budget_usd", None) if override_row is not None else None,
        plan_row.monthly_budget_usd if plan_row else None,
    )
    monthly_budget = Decimal("0") if resolved.cap_usd is None else resolved.cap_usd
    payload = {
        "monthlyBudgetUsd": _money_wire(monthly_budget),
        "usedUsd": _money_wire(used_usd),
    }
    if degraded:
        payload[DEGRADED_FLAG_WIRE] = True
    return payload


async def _disabled_state() -> dict:
    return {"enabled": False, "plan": None, "quota": None, "source": "flag-off"}


async def _state_payload(request: Request, principal: Principal) -> dict:
    """Full enabled state; source resolved stripe -> local (documented order)."""
    session_factory = request.app.state.session_factory
    adapter = _resolve_stripe_adapter(request)
    if adapter is not None:
        try:
            remote = await adapter.fetch_state(principal.teamId)
            async with session_factory() as db:
                limits = await _team_billing_limits(db, principal.teamId, principal)
            return {
                "enabled": True,
                "plan": remote.get("plan") or "free",
                "quota": {
                    "monthlyBudgetUsd": _money_wire(remote.get("monthlyBudgetUsd", 0)),
                    "usedUsd": _money_wire(remote.get("usedUsd", 0)),
                },
                "source": "stripe",
                "limits": limits,
                # M22-M2: tier facts ride along in BOTH sources so the UI can
                # always render what the plan buys (and a cap-hit CTA later).
                **_tier_wire(remote.get("plan")),
            }
        except Exception:  # noqa: BLE001 — adapter failure degrades to local
            pass
    quota = await _quota_payload(session_factory, principal.teamId)
    async with session_factory() as db:
        plan_row = (
            await db.execute(select(BillingPlan).where(BillingPlan.team_id == principal.teamId))
        ).scalar_one_or_none()
        limits = await _team_billing_limits(db, principal.teamId, principal)
    return {
        "enabled": True,
        "plan": plan_row.plan if plan_row is not None else "free",
        "quota": quota,
        "source": "local",
        "limits": limits,
        **_tier_wire(
            plan_row.plan if plan_row is not None else "free",
            overrides=(
                (
                    plan_row.runs_per_day_override,
                    plan_row.context_index_max_chunks_override,
                )
                if plan_row is not None
                else (None, None)
            ),
        ),
    }


def _tier_wire(plan: str | None, overrides=None) -> dict:
    """The M22-M2 ``tierCaps`` block for GET /billing/state responses.

    Resolves the effective caps through harness_contracts.tier_caps; per-team
    0031 override columns win when non-NULL. Never raises: an unreadable
    store degrades to pure tier-defaults — display availability over
    strictness (same posture as _quota_payload).
    """

    def _ov(index: int) -> int | None:
        try:
            value = overrides[index] if overrides is not None else None
        except Exception:  # noqa: BLE001 — malformed override shape ⇒ default
            return None
        return int(value) if value is not None else None

    runs = _ov(0)
    chunks = _ov(1)
    try:
        resolved = tier_caps(
            plan,
            runs_per_day_override=runs,
            context_index_max_chunks_override=chunks,
        )
    except Exception:  # noqa: BLE001 — display must never crash the state read
        resolved = tier_caps("free")
    return {"tierCaps": resolved.to_wire()}


@router.get("/billing/state")
async def billing_state(
    request: Request,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """Current billing state for the caller's team (any authenticated role)."""
    if _billing_mode() is None:
        return await _disabled_state()
    return await _state_payload(request, principal)


class PlanUpdateBody(BaseModel):
    plan: Literal["free", "pro", "team"] | None = None
    monthlyBudgetUsd: Decimal | None = Field(default=None, ge=0, le=100000000)
    maxConcurrentRuns: int | None = Field(default=None, ge=0, le=100)
    budgetAlertPercent: Decimal | None = Field(default=None, ge=0, le=99.99)

    @model_validator(mode="after")
    def has_update(self):
        if all(
            getattr(self, name) is None
            for name in ("plan", "monthlyBudgetUsd", "maxConcurrentRuns", "budgetAlertPercent")
        ):
            raise ValueError("at least one billing or usage limit field is required")
        return self


async def _team_billing_limits(
    db, team_id: str, principal: Principal | None = None
) -> dict[str, Any]:
    can_manage = False
    if principal is not None:
        can_manage = await _billing_manager(db, principal)
    plan = (
        await db.execute(select(BillingPlan).where(BillingPlan.team_id == team_id))
    ).scalar_one_or_none()
    budget = (
        await db.execute(text("SELECT budget_usd FROM teams WHERE id = :t"), {"t": team_id})
    ).scalar_one_or_none()
    plan_budget = float(plan.monthly_budget_usd) if plan else 0
    concurrency_override = plan.concurrent_runs_override if plan else None
    warning_override = plan.budget_warn_pct_override if plan else None
    return {
        "teamId": team_id,
        "monthlyBudgetUsd": float(budget) if budget is not None else plan_budget,
        "maxConcurrentRuns": int(concurrency_override) if concurrency_override else 4,
        "budgetAlertPercent": (
            float(warning_override)
            if warning_override is not None
            else _configured_warn_percent()
        ),
        "concurrentRunsOverride": concurrency_override,
        "budgetAlertPercentOverride": (
            float(warning_override)
            if warning_override is not None
            else None
        ),
        "canManage": can_manage,
    }


async def _billing_manager(db, principal: Principal) -> bool:
    team_role = getattr(principal.role, "value", principal.role)
    try:
        org_id = (await db.execute(
            text("SELECT org_id FROM teams WHERE id = :t"), {"t": principal.teamId}
        )).scalar_one_or_none()
    except Exception:  # noqa: BLE001 — migration 0038 not applied to this scratch store
        if db.in_transaction():
            await db.rollback()
        org_id = None
    if not org_id:
        return team_role == Role.ADMIN.value
    from .orgs import org_role

    return await org_role(db, str(org_id), principal.userId) in {"owner", "billing_admin"}


_ORG_USAGE_SQL = (
    "SELECT p.team_id AS team_id, t.name AS team_name, p.workspace_id AS workspace_id,"
    " l.run_id AS run_id, l.agent_role AS agent_role,"
    " SUM(l.cost_usd) AS usd, COUNT(*) AS rows_n"
    " FROM cost_ledger l JOIN agent_runs r ON r.id = l.run_id"
    " JOIN projects p ON p.id = r.project_id JOIN teams t ON t.id = p.team_id"
    f" WHERE t.org_id = :org AND l.{MONTH_WINDOW_SQL}"
    " GROUP BY p.team_id, t.name, p.workspace_id, l.run_id, l.agent_role"
)
ORG_USAGE_TOP_RUNS = 50


def _usd(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.000001")))


@router.get("/orgs/{org_id}/usage")
async def org_usage(
    org_id: str,
    request: Request,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """Part 57.002/.007: this month's spend across one organization, by team, workspace, run and
    agent role, from the same ledger attribution the budget gate uses. Org owners and billing
    admins only; anyone else, member or not, gets the same 404 (no oracle)."""
    from .orgs import org_role

    async with request.app.state.session_factory() as db:
        if await org_role(db, org_id, principal.userId) not in {"owner", "billing_admin"}:
            raise HTTPException(
                status_code=404, detail=error_body("NOT_FOUND", "organization not found")
            )
        rows = (await db.execute(text(_ORG_USAGE_SQL), {"org": org_id})).all()
    total = Decimal(0)
    teams: dict[str, dict] = {}
    workspaces: dict[str | None, Decimal] = {}
    runs: dict[str, list] = {}
    roles: dict[str, Decimal] = {}
    for r in rows:
        usd = Decimal(str(r.usd or 0))
        total += usd
        team = teams.setdefault(r.team_id, {"teamId": r.team_id, "name": r.team_name, "usd": Decimal(0)})
        team["usd"] += usd
        workspaces[r.workspace_id] = workspaces.get(r.workspace_id, Decimal(0)) + usd
        run = runs.setdefault(r.run_id, [r.team_id, Decimal(0)])
        run[1] += usd
        roles[r.agent_role] = roles.get(r.agent_role, Decimal(0)) + usd
    top = sorted(runs.items(), key=lambda kv: kv[1][1], reverse=True)[:ORG_USAGE_TOP_RUNS]
    return {
        "orgId": org_id,
        "window": "this month (database clock, the budget gate's window)",
        "totalUsd": _usd(total),
        "byTeam": sorted(({**v, "usd": _usd(v["usd"])} for v in teams.values()),
                         key=lambda v: -v["usd"]),
        "byWorkspace": [{"workspaceId": k, "usd": _usd(v)} for k, v in
                        sorted(workspaces.items(), key=lambda kv: -kv[1])],
        "byAgentRole": [{"agentRole": k, "usd": _usd(v)} for k, v in
                        sorted(roles.items(), key=lambda kv: -kv[1])],
        "topRuns": [{"runId": k, "teamId": v[0], "usd": _usd(v[1])} for k, v in top],
        "runCount": len(runs),
    }


def _configured_warn_percent() -> float:
    raw = os.environ.get("HARNESS_TEAM_BUDGET_WARN_PCT", "").strip()
    try:
        value = float(raw) if raw else 80.0
    except ValueError:
        return 80.0
    return value if 0 < value < 100 else 0.0


@router.put("/billing/plan")
async def update_billing_plan(
    body: PlanUpdateBody,
    request: Request,
    principal: Annotated[Principal, Depends(get_principal)],
) -> dict:
    """Upsert the team's billing_plans row (admin-only) and return the state."""
    async with request.app.state.session_factory() as auth_db:
        can_manage = await _billing_manager(auth_db, principal)
    if not can_manage:
        raise HTTPException(
            status_code=403,
            detail=error_body("FORBIDDEN", "billing administrator permission required"),
        )
    async with request.app.state.session_factory() as db:
        before_limits = await _team_billing_limits(db, principal.teamId, principal)
        row = (
            await db.execute(select(BillingPlan).where(BillingPlan.team_id == principal.teamId))
        ).scalar_one_or_none()
        previous = None if row is None else row.plan
        if row is None:
            row = BillingPlan(
                team_id=principal.teamId,
                plan=body.plan or "free",
                monthly_budget_usd=Decimal("0"),
            )
            db.add(row)
        elif body.plan is not None:
            row.plan = body.plan
        if body.monthlyBudgetUsd is not None:
            await db.execute(
                text("UPDATE teams SET budget_usd = :b WHERE id = :t"),
                {"b": float(body.monthlyBudgetUsd), "t": principal.teamId},
            )
        if body.maxConcurrentRuns is not None:
            row.concurrent_runs_override = body.maxConcurrentRuns or None
        if body.budgetAlertPercent is not None:
            row.budget_warn_pct_override = body.budgetAlertPercent
        row.updated_at = datetime.now(UTC)
        await db.commit()
        # C-002 audit: plan changes are money-adjacent and admin-gated. Emitted
        # after commit; detail carries plan names only, never provider secrets.
        if body.plan is not None:
            await emit_billing_plan_changed(
                db,
                actor_user_id=principal.userId,
                team_id=principal.teamId,
                target_id=row.id,
                detail={"from": previous, "to": body.plan},
            )
        if any(
            value is not None
            for value in (body.monthlyBudgetUsd, body.maxConcurrentRuns, body.budgetAlertPercent)
        ):
            from .audit_emit import emit_billing_limits_changed

            after_limits = await _team_billing_limits(db, principal.teamId, principal)
            await emit_billing_limits_changed(
                db,
                actor_user_id=principal.userId,
                team_id=principal.teamId,
                target_id=row.id,
                before=before_limits,
                after={
                    "monthlyBudgetUsd": after_limits["monthlyBudgetUsd"],
                    "maxConcurrentRuns": after_limits["maxConcurrentRuns"],
                    "budgetAlertPercent": after_limits["budgetAlertPercent"],
                },
            )
        return await _state_payload(request, principal)
