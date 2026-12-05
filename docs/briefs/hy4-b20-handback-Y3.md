# hy4 batch 20 hand-back — Y3 (eleven-question multiplayer decision pack)

Assumptions: pin 9fdf62b5; fresh snapshot per option, never stacked; no MAIN production edit, git write or ruling; flips in test_mp_*.py are my drafts, flips elsewhere are repository-tree conflicts.

## Assumptions
Base: docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md plus batches 9–19 evidence. Pin 9fdf62b5. Every option diff was applied to a FRESH snapshot under /private/tmp/hy4-b20/y3/, never stacked; no MAIN production edit, no git write, no ruling, no "best"/"safe" wording. Flips in test_mp_*.py are my drafts pinning today's behaviour; flips in any other test file are repository-tree conflicts.

Plan: 1. locate pinned file+test for all eleven -> verify: 11 rows; 2. apply each option diff to a fresh snapshot -> verify: uniqueness=1 and counts printed; 3. controls on rows 7 and 11 -> verify: FAIL, cmp IDENTICAL, re-run pass; 4. final guard -> verify: production diff empty.

## Status / duration
DONE. 11/11 rows, 32 option diffs applied and run, 2 control re-applications. 2026-11-29 ~18:00–18:40 PKT (see the document for per-option durations).

## Files
- docs/briefs/evidence/mp/multiplayer-decision-pack-2026-11-29.md (737 lines)
- No new test draft was required; existing test_mp_*.py drafts were reused as the pinned set.

## Counts as printed
11 rows; 33 Option headings (32 applied diffs + the shared-diff cross-reference). 24 option runs produced flips, 8 documentation-only runs produced 0 flips. Total 209 failed flips: 153 in my drafts, 56 in repository-tree tests (real conflicts). Row 8 option 2 and Row 6 option 2 share one diff and were run once (39 failed). Row 7 option 1 is flagged as a pure deletion of a check. Per-option last lines and exact commands are in the document's run ledger. My own spot-check of snapshot opt-r11k1 reproduced "14 failed, 8 passed".

## Negative-control evidence
Row 7 (protects: mode-off must stay untakeable): exact old "        if mode is not None and mode.mode == "off":" -> new "        if False:  # MODE-OFF-TAKEABLE", grep -cF = 1; applied run "FAILED ...test_presence_mode_at_the_boundary[off]", "1 failed in 0.94s"; edit-tool revert; "cmp control.py control.py.mine" -> "cmp: IDENTICAL"; re-run "1 passed in 0.55s".
Row 11 (protects: a lost staged copy must stay wedged): exact old "        paths = sorted(p for p, m in manifest.items() if m["action"] == action)" -> new adds the existence filter, grep -cF = 1; applied run "FAILED ...test_wedge_route_matrix", "1 failed in 0.88s"; revert; "cmp staging.py staging.py.mine" -> "cmp: IDENTICAL"; re-run "1 passed in 0.55s".
The X1 alternative (Row 11 option 2) lists BOTH files it touches: staging.py AND api.py.

## Least sure of
The 209 flip total is a sum over focused runs, not a single suite; documentation options report 0 flips because they change no runtime code. Live-PG, browser, docker and real-UI cells remain carried from source evidence, not re-run here. No option is recommended.
