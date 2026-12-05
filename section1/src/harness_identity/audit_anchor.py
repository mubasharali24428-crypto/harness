"""Part 11 and 29 (session 12): an external anchor for the audit chain head.

The chain (migration 0036) is sealed by database triggers and checked by ``verify_chain``. A
principal that can write the table can edit a row and then rebuild every later row and the head
pointer, and ``verify_chain`` stays green. This module closes that gap: a scheduled job appends the
current head (``seq`` and ``row_hash``) to a sink the database role cannot write, and
``verify_anchors`` fails when an anchored row is gone or no longer hashes to its anchored value.

Sink: an append-only JSON-lines file, opened with O_APPEND and fsynced after each line. The
database role has no path to it. Limits (stated in evidence/s12/part11.md): the operating-system
user that runs the app can rewrite the file; rows written after the newest anchor and removed
before the next one are not covered; rows pruned by retention below the oldest surviving row are
indistinguishable from deletions of old anchored rows. Production should point the sink at storage
with a retention or object lock.
"""

from __future__ import annotations

import fcntl
import hmac
import json
import os
from datetime import UTC, datetime
from hashlib import sha256
from typing import Any

from sqlalchemy import text


async def head_row(db: Any) -> dict[str, Any] | None:
    """The newest sealed row (the chain head), or None for an empty chain."""
    row = (
        await db.execute(
            text("SELECT seq, row_hash FROM audit_log WHERE row_hash IS NOT NULL"
                 " ORDER BY seq DESC LIMIT 1")
        )
    ).first()
    return None if row is None else {"seq": int(row[0]), "rowHash": row[1]}


def read_anchors(path: str) -> list[dict[str, Any]]:
    """Every anchor in the sink, oldest first; a missing sink is an empty list."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


_ZERO_MAC = "0" * 64


def _mac(body: dict[str, Any], key: str) -> str:
    """HMAC-SHA256 over the canonical JSON of ``body`` (compact, sorted keys), lowercase hex."""
    text = json.dumps(body, sort_keys=True, separators=(",", ":"))
    return hmac.new(key.encode("utf-8"), text.encode("utf-8"), sha256).hexdigest()


def _last_line(path: str) -> str | None:
    """The last non-blank line of the sink, or None when the file is absent or empty."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        for line in reversed(f.read().splitlines()):
            if line.strip():
                return line
        return None


# ponytail: append_anchor reads the whole file to find the last line. One line per 5 minutes
# is fine; a busier cadence should read only the tail.
def append_anchor(path: str, anchor: dict[str, Any], key: str | None = None) -> None:
    """Append one anchor as a JSON line. With a ``key`` the line also carries ``prevMac`` (the
    previous line's ``mac``, or 64 zeros when there is none) and ``mac``, the HMAC of the line
    without ``mac``. Without a key the line is the unsigned three-field line of session 12.

    Writers hold an exclusive ``flock`` across "read the last line, then append", so two
    replicas cannot fork the chain. The file keeps O_APPEND, mode 0o600 and fsync.
    """
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)  # held across "read the last line, then append"
        body = dict(anchor)
        if key:
            body["prevMac"] = _ZERO_MAC  # empty sink, or an unsigned (legacy) last line
            last = _last_line(path)
            if last is not None:
                try:
                    body["prevMac"] = json.loads(last).get("mac") or _ZERO_MAC
                except ValueError:
                    pass  # not JSON: cannot supply a mac, so the chain starts here
            body["mac"] = _mac(body, key)
        line = (json.dumps(body, sort_keys=True) + "\n").encode("utf-8")
        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)  # closing the descriptor releases the lock


async def anchor_head(
    factory: Any, path: str, now: datetime | None = None, key: str | None = None
) -> dict | None:
    """Append the current head unless the newest anchor already names it. Returns the anchor
    written, or None when the head has not moved."""
    async with factory() as db:
        head = await head_row(db)
    if head is None:
        return None
    anchors = read_anchors(path)
    if anchors and anchors[-1]["seq"] == head["seq"] and anchors[-1]["rowHash"] == head["rowHash"]:
        return None
    anchor = {**head, "anchoredAt": (now or datetime.now(UTC)).isoformat()}
    append_anchor(path, anchor, key)
    return read_anchors(path)[-1]


async def verify_anchors(conn: Any, anchors: list[dict[str, Any]]) -> list[str]:
    """Problems found by checking every anchor against the live table (empty when clean)."""
    problems: list[str] = []
    oldest = (await conn.execute(text("SELECT min(seq) FROM audit_log"))).scalar()
    for anchor in anchors:
        row = (
            await conn.execute(
                text("SELECT row_hash FROM audit_log WHERE seq = :s"), {"s": anchor["seq"]}
            )
        ).first()
        if row is None:
            if oldest is not None and anchor["seq"] < oldest:
                continue  # pruned by retention, below the oldest surviving row
            problems.append(f"anchored row seq {anchor['seq']} is gone")
        elif row[0] != anchor["rowHash"]:
            problems.append(f"anchored row seq {anchor['seq']} was altered after anchoring")
    return problems


def verify_anchor_chain(anchors: list[dict[str, Any]], key: str) -> list[str]:
    """Problems in the signed chain of the sink, one string per defective line (empty when clean).

    Each problem names the 1-based line number. A line without ``mac`` is allowed only before the
    first signed line, so an old unsigned sink can be upgraded in place; after it, an unsigned
    line is an insertion or a stripped signature. No database is touched.

    Not detected (pinned by tests, not solved): dropping the newest lines; a file re-signed by
    someone who holds the key.
    """
    problems: list[str] = []
    seen_signed = False
    previous_mac: str | None = None
    for number, anchor in enumerate(anchors, start=1):
        mac = anchor.get("mac")
        if mac is None:
            if seen_signed:
                problems.append(
                    f"line {number} has no mac: inserted after signed lines, or stripped"
                )
            continue
        seen_signed = True
        expected_prev = previous_mac if previous_mac is not None else _ZERO_MAC
        if anchor.get("prevMac") != expected_prev:
            problems.append(
                f"line {number} breaks the chain: a line was removed, inserted or reordered"
            )
        body = {name: value for name, value in anchor.items() if name != "mac"}
        if not hmac.compare_digest(mac, _mac(body, key)):
            problems.append(f"line {number} was edited, or the key is wrong")
        previous_mac = mac
    return problems
