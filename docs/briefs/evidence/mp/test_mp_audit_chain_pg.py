"""Batch 12 Q5 draft (LIVE POSTGRES, opt-in via HARNESS_TEST_PG): multiplayer audit rows in the hash chain.

The chain is built by migration 0036 (trigger `audit_log_seal`, function `audit_row_hash`) and checked by
`harness_identity.audit_chain.verify_chain`; both need Postgres, so SQLite cannot run them. Uses the
throwaway-database fixture of test_collab_chaos_live_pg.py. Pins CURRENT behaviour; never edits the verifier.
Run exactly like the runbook (docs/briefs/evidence/mp/live-pg-reviewer-runbook-2026-11-28.md).
"""

import logging
import os

import pytest
from sqlalchemy import text

from harness_identity.audit_chain import verify_chain
from harness_orchestrator import collab
from tests.unit.test_collab_chaos_live_pg import _join_all, _p, factory  # noqa: F401

pytestmark = pytest.mark.skipif(
    not os.environ.get("HARNESS_TEST_PG"), reason="HARNESS_TEST_PG not set; live-PG audit chain draft skipped"
)


async def chain_report(factory):
    async with factory() as db:
        return await verify_chain(await db.connection())


async def tamper(factory, sql, **kw):
    """Run SQL with the append-only/seal triggers off (superuser of the throwaway server only)."""
    async with factory() as db:
        await db.execute(text("ALTER TABLE audit_log DISABLE TRIGGER USER"))
        await db.execute(text(sql), kw)
        await db.execute(text("ALTER TABLE audit_log ENABLE TRIGGER USER"))
        await db.commit()


async def seed(factory):
    """A real multiplayer story: join, lead, request, deny-audit, approve, redirect, handoff."""
    await _join_all(factory, ["lead", "eng", "eng2"])
    await collab.claim_leader(factory, _p("lead"), "r1")
    a = await collab.request_approval(factory, _p("eng"), "r1", "delete", ["a.py"], "rm", "-x")
    await collab.audit_denial(factory, _p("eng2"), "r1", "POST /runs/r1/leader", "LEADER_EXISTS", 409)
    await collab.decide_approval(factory, _p("lead"), "r1", a["id"], True, a["digest"])
    await collab.redirect(factory, _p("lead"), "r1", "scope_change", "narrow", "risk", "q3")
    return a


async def actions(factory):
    async with factory() as db:
        return [r[0] for r in (await db.execute(text("SELECT action FROM audit_log ORDER BY seq"))).all()]


async def test_collab_rows_including_denials_are_chained_and_verify_clean(factory):
    """Every row of a real collab session, the `authz.denied` refusal row included, has a chain position and verifies."""
    await seed(factory)
    acts = await actions(factory)
    assert "authz.denied" in acts and "approval.approved" in acts
    async with factory() as db:
        loose = (await db.execute(text("SELECT count(*) FROM audit_log WHERE chain_pos IS NULL"))).scalar_one()
    rep = await chain_report(factory)
    assert loose == 0 and rep.ok and rep.rows_checked == len(acts) and rep.problems == []


async def test_editing_an_approval_row_detail_is_detected_and_named(factory):
    """Rewriting the digest inside the `approval.approved` row breaks that row's hash."""
    await seed(factory)
    await tamper(factory, "UPDATE audit_log SET detail = jsonb_set(detail, '{digest}', '\"forged\"')"
                          " WHERE action = 'approval.approved'")
    rep = await chain_report(factory)
    assert not rep.ok and rep.problems
    async with factory() as db:
        seq = (await db.execute(text("SELECT seq FROM audit_log WHERE action = 'approval.approved'"))).scalar_one()
    assert any(str(seq) in p for p in rep.problems)


async def test_deleting_a_middle_row_is_detected(factory):
    """Removing the denial row from the middle of the story breaks the link to the next row."""
    await seed(factory)
    await tamper(factory, "DELETE FROM audit_log WHERE action = 'authz.denied'")
    rep = await chain_report(factory)
    assert not rep.ok and rep.problems


async def test_deleting_the_newest_row_is_detected_by_the_chain_head(factory):
    """The singleton audit_chain_head is ahead of the last remaining row after the newest row is removed."""
    await seed(factory)
    await tamper(factory, "DELETE FROM audit_log WHERE seq = (SELECT max(seq) FROM audit_log)")
    rep = await chain_report(factory)
    assert not rep.ok and rep.problems


async def test_a_forged_row_written_around_the_seal_trigger_is_flagged(factory):
    """A fake `approval.approved` row inserted with the seal trigger off has no chain position."""
    await seed(factory)
    async with factory() as db:
        await db.execute(text("ALTER TABLE audit_log DISABLE TRIGGER audit_log_seal"))
        await db.execute(text("INSERT INTO audit_log (actor_kind, action, target_type, target_id, detail, ts)"
                              " VALUES ('human', 'approval.approved', 'agent_run', 'r1', '{}'::jsonb, now())"))
        await db.execute(text("ALTER TABLE audit_log ENABLE TRIGGER audit_log_seal"))
        await db.commit()
    rep = await chain_report(factory)
    assert not rep.ok and rep.problems


async def test_swapping_two_rows_actions_is_detected(factory):
    """Exchanging the `action` of two rows (a reorder in effect) changes both hashes."""
    await seed(factory)
    await tamper(factory,
                 "UPDATE audit_log a SET action = b.action FROM audit_log b"
                 " WHERE (a.action, b.action) IN (('approval.approved','approval.requested'),"
                 "('approval.requested','approval.approved'))")
    rep = await chain_report(factory)
    assert not rep.ok and rep.problems


async def test_the_database_itself_refuses_an_edit_with_triggers_on(factory):
    """Without the superuser trigger switch, UPDATE and DELETE on audit_log fail inside the database."""
    await seed(factory)
    async with factory() as db:
        with pytest.raises(Exception, match="append-only"):
            await db.execute(text("UPDATE audit_log SET action = 'x' WHERE action = 'approval.approved'"))
            await db.commit()


async def test_denial_rows_past_the_per_minute_cap_are_dropped_not_chained(factory, caplog):
    """DENIAL_AUDIT_CAP (120/min/principal): row 121 is one `DENIAL_AUDIT_CAP` marker, the rest write nothing."""
    collab._denial_window.clear()
    caplog.set_level(logging.ERROR)
    await _join_all(factory, ["eng2"])
    for i in range(135):
        await collab.audit_denial(factory, _p("eng2"), "r1", f"POST /x{i}", "NOT_LEADER", 403)
    async with factory() as db:
        n = (await db.execute(text("SELECT count(*) FROM audit_log WHERE action = 'authz.denied'"))).scalar_one()
        marker = (await db.execute(text("SELECT count(*) FROM audit_log WHERE detail->>'reason' = 'DENIAL_AUDIT_CAP'"))).scalar_one()
    assert n == collab.DENIAL_AUDIT_CAP + 1 and marker == 1
    assert (await chain_report(factory)).ok
