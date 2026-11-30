"""Part 31 (2026-11-29): the data map stays complete and its privacy claims stay true.

- every table the migrations leave in place is classified in docs/data-map.md (31.001/.005);
- the participant notice exists and covers every class a participant is told about (31.009);
- the UI ships no analytics SDK or external script (31.001/.010);
- the demo seed cannot read tenant data: it imports no database driver (31.008);
- every test the data map cites as proof still exists.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_MAP = (ROOT / "docs" / "data-map.md").read_text(encoding="utf-8")
STMT = re.compile(r"(?i)(create)\s+table\s+(?:if\s+not\s+exists\s+)?([a-z_][a-z0-9_]*)"
                  r"|(drop)\s+table\s+(?:if\s+exists\s+)?([a-z_][a-z0-9_]*)"
                  r"|alter\s+table\s+(?:if\s+exists\s+)?([a-z_][a-z0-9_]*)\s+(rename)\s+to\s+([a-z_][a-z0-9_]*)")


def live_tables() -> set[str]:
    """Tables left after applying every migration in order (creates, drops, renames)."""
    live: set[str] = set()
    for path in sorted((ROOT / "section1" / "migrations").glob("*.sql")):
        for m in STMT.finditer(re.sub(r"--[^\n]*", "", path.read_text(encoding="utf-8"))):
            if m.group(1):
                live.add(m.group(2).lower())
            elif m.group(3):
                live.discard(m.group(4).lower())
            else:
                live.discard(m.group(5).lower())
                live.add(m.group(7).lower())
    return {t for t in live if not re.fullmatch(r"agent_events_\d{4}.*", t)}


def test_every_table_is_classified_in_the_data_map():
    tables = live_tables()
    assert len(tables) > 100  # the parser still sees the schema
    missing = sorted(t for t in tables if f"`{t}`" not in DATA_MAP)
    assert not missing, f"classify these tables in docs/data-map.md: {missing}"


def test_participant_notice_covers_what_participants_are_told():
    notice = (ROOT / "docs" / "participant-data-notice.md").read_text(encoding="utf-8")
    for topic in ("What we record", "What we do not record", "Where your data can go", "How long we keep it",
                  "Usage numbers", "Request logs", "SUBPROCESSORS.md", "/settings/account"):
        assert topic in notice, topic


def test_the_ui_ships_no_analytics_sdk_or_external_script():
    pkg = json.loads((ROOT / "section7" / "package.json").read_text(encoding="utf-8"))
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    banned = re.compile(r"analytics|gtag|segment|posthog|mixpanel|amplitude|hotjar|plausible|sentry|datadog")
    assert not [d for d in deps if banned.search(d)]
    for page in (ROOT / "section7" / "app").rglob("*.tsx"):
        assert not re.search(r"<script[^>]*\bsrc=|next/script", page.read_text(encoding="utf-8")), page


def test_the_demo_seed_cannot_read_tenant_data():
    seed = (ROOT / "deploy" / "seed_demo.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(sqlalchemy|asyncpg|psycopg|sqlite3)\b", seed, re.M)


def test_every_test_the_data_map_cites_exists():
    sources = "\n".join(p.read_text("utf-8") for p in ROOT.glob("section*/tests/**/*.py"))
    for name in set(re.findall(r"`(test_\w+)`", DATA_MAP)):
        assert f"def {name}(" in sources, f"data-map.md cites {name}, which no longer exists"
