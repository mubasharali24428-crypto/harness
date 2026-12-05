"""Part 11, named limit 11: the audit anchor file is only as safe as its storage.

With ``HARNESS_AUDIT_ANCHOR_KEY`` set each anchor line is signed in a chain (``prevMac`` and
``mac``), so an edit, deletion or reorder of the sink file is detected by anyone who holds a key
the file's storage does not hold. These tests use ``tmp_path`` and no database, except the one
that builds the head by hand on an in-memory SQLite engine. The test key is a placeholder.
"""

import json
import os
import stat
import subprocess
import sys
import threading
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from harness_identity.audit_anchor import (
    anchor_head,
    append_anchor,
    read_anchors,
    verify_anchor_chain,
)

KEY = "TEST_KEY_PLACEHOLDER"
OTHER_KEY = "TEST_KEY_PLACEHOLDER_OTHER"
ZEROS = "0" * 64
ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "section1" / "scripts" / "verify_audit_chain.py"


def _anchor(seq: int) -> dict:
    return {
        "seq": seq,
        "rowHash": f"hash-{seq}",
        "anchoredAt": f"2026-12-04T00:00:{seq:02d}+00:00",
    }


def _signed_file(tmp_path: Path, n: int = 4) -> Path:
    """A sink with ``n`` signed lines, written through ``append_anchor`` so the format under test
    is the one the app writes."""
    path = tmp_path / "anchors.jsonl"
    for seq in range(1, n + 1):
        append_anchor(str(path), _anchor(seq), KEY)
    return path


def _write_lines(path: Path, lines: list[dict]) -> None:
    """Rewrite the sink the way someone with write access to the file would."""
    path.write_text(
        "".join(json.dumps(line, sort_keys=True) + "\n" for line in lines), encoding="utf-8"
    )


def _problem_lines(problems: list[str]) -> set[int]:
    """The 1-based line numbers named by the problem strings (``line <n>``)."""
    return {int(word) for p in problems for word in p.split() if word.isdigit()}


def test_signed_lines_verify_clean(tmp_path):
    path = _signed_file(tmp_path)
    assert verify_anchor_chain(read_anchors(path), KEY) == []


def test_editing_a_field_in_a_middle_line_is_reported_at_that_line(tmp_path):
    path = _signed_file(tmp_path)
    lines = read_anchors(path)
    lines[1]["rowHash"] = "edited"
    _write_lines(path, lines)
    problems = verify_anchor_chain(read_anchors(path), KEY)
    assert _problem_lines(problems) == {2}
    assert "edited" in problems[0]


def test_deleting_a_middle_line_is_reported_as_a_broken_chain(tmp_path):
    path = _signed_file(tmp_path)
    lines = read_anchors(path)
    _write_lines(path, [lines[0], lines[2], lines[3]])
    problems = verify_anchor_chain(read_anchors(path), KEY)
    assert _problem_lines(problems) == {2}
    assert "removed, inserted or reordered" in problems[0]


def test_deleting_the_first_signed_line_is_reported(tmp_path):
    path = _signed_file(tmp_path)
    lines = read_anchors(path)
    _write_lines(path, lines[1:])
    problems = verify_anchor_chain(read_anchors(path), KEY)
    assert _problem_lines(problems) == {1}
    assert "removed, inserted or reordered" in problems[0]


def test_swapping_two_lines_is_reported(tmp_path):
    path = _signed_file(tmp_path)
    lines = read_anchors(path)
    lines[1], lines[2] = lines[2], lines[1]
    _write_lines(path, lines)
    problems = verify_anchor_chain(read_anchors(path), KEY)
    # line 2 lost its predecessor and line 3 lost its successor link; line 4 follows a
    # different mac now, so its prevMac no longer matches either
    assert _problem_lines(problems) == {2, 3, 4}


def test_an_unsigned_line_inserted_after_signed_lines_is_reported(tmp_path):
    path = _signed_file(tmp_path)
    lines = read_anchors(path)
    _write_lines(path, [*lines, _anchor(99)])
    problems = verify_anchor_chain(read_anchors(path), KEY)
    assert _problem_lines(problems) == {5}


def test_verifying_with_another_key_reports_every_signed_line(tmp_path):
    path = _signed_file(tmp_path)
    problems = verify_anchor_chain(read_anchors(path), OTHER_KEY)
    assert _problem_lines(problems) == {1, 2, 3, 4}


def test_an_old_unsigned_file_upgrades_in_place(tmp_path):
    path = tmp_path / "anchors.jsonl"
    append_anchor(str(path), _anchor(1))  # legacy lines, written before the key existed
    append_anchor(str(path), _anchor(2))
    append_anchor(str(path), _anchor(3), KEY)
    append_anchor(str(path), _anchor(4), KEY)
    assert verify_anchor_chain(read_anchors(path), KEY) == []
    assert read_anchors(path)[2]["prevMac"] == ZEROS


def test_with_no_key_the_written_line_is_exactly_the_old_three_field_line(tmp_path):
    path = tmp_path / "anchors.jsonl"
    anchor = {"seq": 7, "rowHash": "abc", "anchoredAt": "2026-12-04T00:00:00+00:00"}
    append_anchor(str(path), anchor)
    assert path.read_text(encoding="utf-8") == (
        '{"anchoredAt": "2026-12-04T00:00:00+00:00", "rowHash": "abc", "seq": 7}\n'
    )
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600


def test_16_threads_appending_at_once_leave_a_clean_chain_of_16_lines(tmp_path):
    path = tmp_path / "anchors.jsonl"
    start = threading.Barrier(16)

    def worker(seq: int) -> None:
        start.wait()
        append_anchor(str(path), _anchor(seq), KEY)

    threads = [threading.Thread(target=worker, args=(seq,)) for seq in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    anchors = read_anchors(path)
    assert len(anchors) == 16
    assert verify_anchor_chain(anchors, KEY) == []


def test_known_limit_a_dropping_the_newest_lines_still_verifies_clean(tmp_path):
    path = _signed_file(tmp_path, 5)
    lines = read_anchors(path)
    _write_lines(path, lines[:3])
    assert verify_anchor_chain(read_anchors(path), KEY) == []


def test_known_limit_b_a_file_resigned_with_the_key_verifies_clean(tmp_path):
    original = _signed_file(tmp_path, 3)
    rewritten = read_anchors(original)
    rewritten[1]["rowHash"] = "rewritten"
    fresh = tmp_path / "resigned.jsonl"
    for anchor in rewritten:
        anchor = {name: value for name, value in anchor.items() if name not in ("mac", "prevMac")}
        append_anchor(str(fresh), anchor, KEY)
    assert verify_anchor_chain(read_anchors(fresh), KEY) == []


async def test_anchor_head_with_a_key_signs_the_line_and_skips_an_unmoved_head(tmp_path):
    engine = create_async_engine("sqlite+aiosqlite://")
    try:
        async with engine.begin() as conn:
            await conn.execute(
                text("CREATE TABLE audit_log (seq INTEGER PRIMARY KEY, row_hash TEXT)")
            )
            await conn.execute(text("INSERT INTO audit_log (seq, row_hash) VALUES (1, 'h1')"))
        factory = async_sessionmaker(engine, expire_on_commit=False)
        sink = str(tmp_path / "anchors.jsonl")
        anchor = await anchor_head(factory, sink, key=KEY)
        assert anchor is not None and "mac" in anchor
        assert anchor["prevMac"] == ZEROS
        assert await anchor_head(factory, sink, key=KEY) is None
        assert len(read_anchors(sink)) == 1
    finally:
        await engine.dispose()


def test_cli_with_a_signed_sink_and_no_key_exits_2_before_touching_the_database(tmp_path):
    path = _signed_file(tmp_path)
    env = dict(os.environ)
    env.pop("HARNESS_AUDIT_ANCHOR_KEY", None)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "section1" / "src")])
    run = subprocess.run(
        [sys.executable, str(SCRIPT), "--anchors", str(path), "postgresql://u:***@127.0.0.1:1/x"],
        env=env, capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 2
    assert "HARNESS_AUDIT_ANCHOR_KEY" in run.stderr
    assert "Connect call failed" not in run.stderr  # the database was never contacted
