# hy4 batch 20 hand-back — Y2

Assumptions: read-only snapshot 9fdf62b5; four dirs section1/4/5 + contracts; no rulings; pins assert current behaviour; no live server/browser; $0 spend.
Plan: 1 shapes -> verify grep + shape table; 2 v4 extractor -> verify 46/46 known, 32/32 reviewer, diff; 3 routes -> verify 366/112/26; 4 UI -> verify 5 tables; 5 lists -> verify 86/2/177; 6 vitest + controls -> verify 109 twice, 4 FAIL+cmp.

## Status / duration
DONE. 2026-11-29 ~18:14–18:34 local. All commands executed in snapshot; no production writes.

## Files
- docs/briefs/evidence/mp/extract_codes_ast_v4.py — 509 codes / 2077 sites; 46/46 known sites PASS; 32/32 reviewer codes present; added 71, removed 0.
- docs/briefs/evidence/mp/ui-error-code-gap-v4-2026-11-29.md — full shape table, 32 reviewer file:lines, all-code route table, UI map, lists A/B/C in full, control evidence.
- docs/briefs/evidence/mp/{collabModel,controlApi,discussionApi,notificationsApi,libapi,noTable}.gap4.test.tsx — six drafts; copied into snapshot section7 for the two runs.
- docs/briefs/hy4-b20-handback-Y2.md — this file.

## Counts as printed
v3: 438 codes / 915 sites, 37 callees. v4: 509 codes / 2077 sites, 59 shapes, 46/46 known sites PASS, 32/32 missing-v3 codes found, diff added 71 / removed NONE (0). Shapes first: 63 literal code sites / 46 codes / 32 absent from v3.
Routes: 366 codes with method+path, 112 N/A config/background, 26 UNRESOLVED across 19 helpers (target <=40 met). UI: 5 tables; A=86, B=2 (NO_BRIEF, RATE_LIMIT_EXCEEDED), C=177.
Vitest run 1: Test Files 6 passed (6); Tests 109 passed (109), Start at 18:31:52.
Vitest run 2: Test Files 6 passed (6); Tests 109 passed (109), Start at 18:32:55.

## Negative-control evidence
1. Backend dict literal: v4 listed HY4_GAP4_PROBE, v3 did not (grep -c 0) -> expected FAIL; cmp identical after edit-tool restore; grep -cF old text = 1. Protects shape coverage.
2. List-A key: first attempt VACUOUS (4 passed) because pins were hardcoded; reported, replaced with it.each(LIST_A) 86 keys; retry FAILED "list A key present | NOT_LEADER", 1 failed | 29 passed; cmp identical. Protects A completeness.
3. Dead key: adding ZZZ_NO_BACKEND_SITE FAILED dead-key guard, 1 failed | 29 passed; cmp identical. Protects B.
4. Fallthrough: mutating controlApi fallback to MUTATED MUTATED FAILED two pins, 2 failed | 20 passed; cmp identical. Protects C shows-today text.

## Least sure of
- Static call graph leaves 26 codes unresolved (19 helper names); TIER_CAP_REACHED is a capHit body field, GUEST_PORTAL_ONLY is reached via Depends(get_principal). No live response/browser.
- UI route mapping is grep-based; transport-only clients are excluded from no-table display cases, so C may miss codes surfaced only by a component that imports them.
- v4 keeps config prefixes and computed-dict placeholders to preserve v3 as a subset; they are not asserted as browser errors.

NEEDS-REVIEWER-RUN: none.
