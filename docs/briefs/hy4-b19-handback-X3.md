# hy4 batch 19 hand-back — X3 (UI error-code coverage, third attempt)

## Assumptions
Snapshot 9fdf62b5; extractor built from the printed helper/class inventory; reachability decided only after grepping the UI path strings; five UI tables tested; no wording rulings.
Plan: 1. print every raise helper/class/constant/tuple -> verify: inventory; 2. v3 extractor + known sites + second method -> verify: 8/8 pass, disagreements named; 3. all sites x routes -> verify: 438-row table; 4. five UI tables + it.each vitest -> verify: counts twice; 5. four controls -> verify: FAIL + cmp.

## Status / duration
DONE. 2026-11-29 ~16:25–16:55 PKT.

## Files
- `docs/briefs/evidence/mp/extract_codes_ast_v3.py` — **438 codes / 915 sites**; all 8 named known sites PASS.
- `docs/briefs/evidence/mp/test_extract_codes_v3_checks.py` — **2 passed** twice (section1 venv).
- `docs/briefs/evidence/mp/{collabModel,control,discussion,notifications,libapi}.codes3.test.tsx` — vitest runs twice: **27, 20, 24, 7, 15 passed** respectively (26+1, 19+1, 23+1, 6+1, 14+1 cases).
- `docs/briefs/evidence/mp/ui-error-code-reachability-v3-2026-11-29.md` — 438-row code x all sites x routes table.

## Counts as printed
Callee inventory: 37 names called with an uppercase literal in args 0-2 (includes `DiscussionError`, `_http`, `err`, `_refuse`, `_err`, `_fail`). Known sites: BAD_BODY discussion.py:557/646, AGENT_BUDGET_EXHAUSTED agent_tree.py:723, PRESENCE_DISABLED presence.py:322, TOO_MANY_DEVICES presence.py:360, DIGEST_MISMATCH collab.py:1135 (tuple assignment), LEADER_MUST_HAND_OFF participation.py:37 (constant), LAST_OWNER orgs.py:483/848/905 + workspaces.py:720, BAD_BRIEF assignment_plan.py:106/110 — all PASS. Second method (loose regex): 777 candidates, 339 loose-only, 0 v3-only; the loose set includes non-codes, so 438 is still a floor.
Five UI tables: collabModel PLAIN_ERRORS 26, controlApi MESSAGES 19, discussionApi MESSAGES 23, notificationsApi MESSAGES 6, src/lib/api FRIENDLY_ERROR_MESSAGES 14. Path-string hits: BAD_BRIEF `planning/planningApi.ts:51`; LAST_OWNER `governanceApi.ts:134` (member PATCH) and orgs.py:848; ALREADY_MEMBER `/invites/accept` has **no UI hit**; ADAPTER_REGISTERED `observersSection.tsx:24` GET `/adapters` (register route not called); agent routes `controlApi.ts:105-107`; presence heartbeat `controlApi.ts:88`.

## Negative-control evidence
Four controls, each `grep -cF` = 1, each seen to FAIL, each restored:
1. discussionApi.ts DELETE the whole `BAD_BODY` line → `1 failed | 23 passed` (only BAD_BODY) — proves it.each isolates a deleted key.
2. extractor `      if nm not in known: continue` → add `or nm == "DiscussionError"` → `1 failed, 1 passed`, `AssertionError: ('BAD_BODY', [])`.
3. collabModel.ts `NOT_LEADER` text → `MUTATED text.` → `1 failed | 26 passed`.
4. src/lib/api.ts DELETE the two-line `RATE_LIMITED` entry → `1 failed | 14 passed`.
All restores verified; the discussion key was restored to its exact original line.

## Least sure of
The 438-row table maps helper sites to their enclosing function/helper; callers were resolved for a sample (BAD_BRIEF→propose→assignment-plans route, BAD_BODY→create/edit, DIGEST_MISMATCH→decide_approval), not for all 915 sites. Classification of codes from a single site is avoided in the hand-back; the table itself prints all sites per code. 339 loose-only candidates were not individually adjudicated. No live UI or 429 response was exercised.
