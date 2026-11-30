"""Part 51.010 (2026-11-29): the org-admin / session-leadership boundary stays documented and true.

- docs/organizations.md keeps the boundary section and every test it cites as proof still exists;
- Section 4's run control code (collab.py, control.py) reads no org role, so an org role cannot lead or take over a run.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOC = (ROOT / "docs" / "organizations.md").read_text(encoding="utf-8")
SECTION = DOC.split("## Organization admin powers and session leadership (part 51.010)", 1)


def test_boundary_section_exists_and_cites_live_tests():
    assert len(SECTION) == 2, "51.010 boundary section missing from docs/organizations.md"
    body = SECTION[1].split("\n## ", 1)[0]
    for phrase in ("never makes someone a run's leader", "**team** role", "execution stop", "no seat"):
        assert phrase in body, phrase
    sources = "\n".join(p.read_text("utf-8") for p in ROOT.glob("section*/tests/**/*.py"))
    cited = set(re.findall(r"`(test_\w+)`", body))
    assert len(cited) >= 8
    for name in cited:
        assert re.search(rf"def {name}\(", sources), f"organizations.md cites {name}, which no longer exists"


def test_run_control_reads_no_org_role():
    for name in ("collab.py", "control.py"):
        src = (ROOT / "section4" / "src" / "harness_orchestrator" / name).read_text(encoding="utf-8")
        assert not re.search(r"org_members|org_role|organizations", src), name
