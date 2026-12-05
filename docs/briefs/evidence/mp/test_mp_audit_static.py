"""Batch 12 Q5 draft (no database): the multiplayer audit writers cannot bypass the hash chain by construction.

Scans the source text of section4/src and section1/src. Pins CURRENT behaviour:
* no code path UPDATEs or DELETEs audit_log (the database trigger `audit_log_no_update` also forbids UPDATE);
* every `INSERT INTO audit_log (...)` column list leaves out the chain columns, so the AFTER INSERT seal trigger
  (migration 0036) is the only thing that can set chain_pos / prev_hash / row_hash.
Run from the snapshot's section4/tests/unit/ (ROOT is found from this file's location).
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SRC = [ROOT / "section4" / "src", ROOT / "section1" / "src"]
MULTIPLAYER = ["collab.py", "discussion.py", "presence.py", "participation.py", "notify.py", "control.py"]
CHAIN_COLS = {"chain_pos", "prev_hash", "row_hash", "seq"}


def py_files():
    for base in SRC:
        for p in base.rglob("*.py"):
            if ".egg-info" not in str(p):
                yield p


def test_no_source_updates_or_deletes_audit_log():
    """The only writes to audit_log in application code are INSERTs."""
    bad = []
    for p in py_files():
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"(UPDATE\s+audit_log\b|DELETE\s+FROM\s+audit_log\b)", t, re.I):
            bad.append(f"{p.relative_to(ROOT)}:{t.count(chr(10), 0, m.start()) + 1}")
    assert bad == []


def insert_sites():
    """Every `INSERT INTO audit_log` occurrence with the words between it and the next VALUES (the column list,
    even when it is split over several string literals)."""
    out = []
    for p in py_files():
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"INSERT\s+INTO\s+audit_log\b", t, re.I):
            tail = t[m.end(): m.end() + 600]
            head = re.split(r"VALUES", tail, maxsplit=1, flags=re.I)[0]
            cols = set(re.findall(r"[a-z_]+", head, re.I))
            out.append((p.relative_to(ROOT).as_posix(), t.count("\n", 0, m.start()) + 1, cols))
    return out


def test_no_insert_names_a_chain_column():
    """Nobody writes chain_pos, prev_hash, row_hash or seq by hand."""
    offenders = [(f, l) for f, l, cols in insert_sites() if cols & CHAIN_COLS]
    assert offenders == []


@pytest.mark.parametrize("module", MULTIPLAYER)
def test_each_multiplayer_module_writes_audit_only_through_plain_inserts(module):
    """Where a multiplayer module writes audit rows itself, every site is a plain INSERT (checked above) and
    the module has no other audit_log statement."""
    p = ROOT / "section4" / "src" / "harness_orchestrator" / module
    if not p.exists():
        p = ROOT / "section1" / "src" / "harness_identity" / ("notifications.py" if module == "notify.py" else module)
    t = p.read_text(encoding="utf-8")
    stmts = re.findall(r"(INSERT\s+INTO|UPDATE|DELETE\s+FROM|FROM|JOIN)\s+audit_log\b", t, re.I)
    assert all(s.upper().startswith("INSERT") for s in stmts), (module, stmts)


def test_the_inventory_of_writer_sites_is_pinned():
    """Count of raw INSERT sites (all in section4/src/harness_orchestrator; section1 writes through the ORM `write_audit`): a new writer must be reviewed here."""
    sites = insert_sites()
    files = sorted({f for f, _, _ in sites})
    assert len(sites) == 19 and "section4/src/harness_orchestrator/collab.py" in files \
        and "section4/src/harness_orchestrator/discussion.py" in files \
        and "section4/src/harness_orchestrator/presence.py" in files
