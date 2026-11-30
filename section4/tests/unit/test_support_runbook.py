"""Part 55 (2026-11-29): the support runbook stays complete and the run read support relies on stays content-free."""

import re
from pathlib import Path

from harness_orchestrator.api import AggregateStepOut, RunAggregateResponse

ROOT = Path(__file__).resolve().parents[3]
RUNBOOK = ROOT / "docs" / "runbooks" / "support.md"
CONTENT_FIELDS = {"goal", "prompt", "finalResponse", "content", "diff", "files", "transcript", "message"}


def test_support_runbook_covers_directives_005_007_009_010():
    text = RUNBOOK.read_text(encoding="utf-8")
    for heading in ("(55.005)", "(55.007)", "(55.009)", "(55.010)"):
        assert heading in text, f"support.md lost the section for {heading}"
    # Every test the runbook cites as proof still exists.
    for name in re.findall(r"`(?:[\w/]+\.py::)?(test_\w+)`", text):
        hits = [p for p in ROOT.glob("section*/tests/**/*.py") if f"def {name}(" in p.read_text("utf-8")]
        assert hits, f"support.md cites {name}, which no longer exists"


def test_the_run_read_support_uses_returns_no_user_content():
    for model in (RunAggregateResponse, AggregateStepOut):
        leaked = CONTENT_FIELDS & set(model.model_fields)
        assert not leaked, f"{model.__name__} exposes {sorted(leaked)}; support.md promises a content-free run read"
