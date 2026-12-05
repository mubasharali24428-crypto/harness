"""Batch 19 X3 draft: extractor v3 must find each known non-obvious raise site."""
import sys
from pathlib import Path
sys.path.insert(0, "/Users/user/untitled folder 2/harness/docs/briefs/evidence/mp")
import extract_codes_ast_v3 as E

KNOWN = {
    "BAD_BODY": ("discussion.py", 557),
    "AGENT_BUDGET_EXHAUSTED": ("agent_tree.py", 723),
    "PRESENCE_DISABLED": ("presence.py", 322),
    "TOO_MANY_DEVICES": ("presence.py", 360),
    "DIGEST_MISMATCH": ("collab.py", 1135),
    "LEADER_MUST_HAND_OFF": ("participation.py", 37),
    "LAST_OWNER": ("orgs.py", 483),
    "BAD_BRIEF": ("assignment_plan.py", 106),
}


def test_all_known_sites_are_extracted():
    for code, (file, line) in KNOWN.items():
        hits = E.sites.get(code, [])
        assert any(f == file and n == line for f, n, _, _ in hits), (code, hits[:5])


def test_all_last_owner_sites_are_extracted():
    hits = [(f, n) for f, n, _, _ in E.sites.get("LAST_OWNER", [])]
    for site in [("orgs.py", 483), ("orgs.py", 848), ("orgs.py", 905), ("workspaces.py", 720)]:
        assert site in hits, (site, hits)
