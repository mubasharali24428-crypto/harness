# hy4 batch 18 hand-back — W3 (UI error-code reachability, redone)

## Assumptions
Snapshot 9fdf62b5; AST over both src trees; UI reachability read from section7 static URL literals plus the run panel's dynamic helpers; only reachable codes get a text class. node_modules symlinked from the main checkout into the snapshot; no install, no production edit, no wording ruling.
Plan: 1. AST + regex reconciliation -> verify: named 4-code disagreement; 2. print UI URLs -> verify: 47 literals + helpers; 3. it.each vitest -> verify: 134 passed twice; 4. three controls -> verify: FAIL + cmp; 5. 134-row table.

## Status / duration
DONE. 2026-11-29 ~11:41–11:56 PKT.

## Files
- `docs/briefs/evidence/mp/extract_codes_ast.py` — stdlib AST extractor (128 codes / 345 sites).
- `docs/briefs/evidence/mp/collab.codes2.test.tsx` — **134 passed** twice (134 it.each cases + no extra it).
- `docs/briefs/evidence/mp/ui-error-code-reachability-2026-11-29.md` — 134-row table and reconciliation.

## Counts as printed
Printed regex over the same ten files: **68 codes / 160 sites** (batch 17's number). AST with the same four callee names over the same ten files: **72 codes / 167 sites** (the reviewer's number). The four missed by the regex are multi-line calls: BAD_PERMISSIONS (control.py:664), EMPTY_EDIT (control.py:668), SELF_APPROVAL (collab.py:1118), NOT_APPROVED (collab.py:1193). Full-tree regex: 87 codes / 258 sites; 19 codes outside the ten files are named in the doc. UI-table-only codes: 6. Vitest union = 134; class counts: 23 specific plainError, 7 specific friendlyError, 36 raw-message fallback, 62 no UI action reaches this route, 6 UI-table-only. MEMBER_LIMIT_REACHED, OWNER_CANNOT_LEAVE and LAST_OWNER are in the last class.

## Negative-control evidence
Three controls, each `grep -cF` = 1, each seen to FAIL, each restored `cmp IDENTICAL`:
1. collabModel.ts DELETE the whole line `  BAD_ACTION: "That kind of change is not supported.",` → `1 failed | 133 passed` (only BAD_ACTION) — proves it.each isolates a deleted code.
2. controlApi.ts `LEASE_HELD: "Someone else holds control right now. Request it instead.",` → `LEASE_HELD: "MUTATED text.",` → `1 failed | 133 passed` (only LEASE_HELD).
3. collabModel.ts `return ... ? PLAIN_ERRORS[code] : null;` → `... : "";` → `108 failed | 26 passed`, i.e. exactly the 26 PLAIN_ERRORS entries keep passing.
After all restores: 134 passed again.

## Least sure of
Reachability is a static module-to-route-family mapping, not a runtime trace: a code from a module with some reachable routes is not proven to be raised by a route the UI actually calls. The 6 UI-table-only codes have no AST site in the two source trees and may come from other sections or dynamic construction; no claim is made about where they are raised.
