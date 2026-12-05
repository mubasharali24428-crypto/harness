# hy4 batch 9 hand-back — M6 (B-09 threat-model input sheet)

## Assumptions

Same snapshot `0c5a064b`. Document only, no edits to source or tests. "Input" means a person models it; the sheet deliberately contains no verdict, sign-off, or words asserting a security posture. Every fact in Table B and every Table A row cites a file:line that was opened; a Path key at the top expands short filenames to snapshot paths. Rate limits were read from the installed limiter registry, not assumed.

Plan: 1. enumerate per-route assets/principals/audits/limits -> verify: 51 Table A rows. 2. collect trust-boundary facts -> verify: 16 numbered facts with file:line. 3. write questions only -> verify: 7 questions, no answers. 4. re-checkrefs -> verify: line numbers resolve.

## Status / duration

DONE. 2026-11-28 21:41–21:44 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/threat-model-inputs-2026-11-28.md`

## Verification counts as recorded in the document

`Claim count with file:line = 16 numbered facts + 51 Table A rows = 67`. `Paths opened for this sheet = 14` (listed in the document). A script extracted 111 file:line references from the sheet and checked them against the snapshot: the 13 distinct filename forms resolve to the 12 distinct files in the Path key, with `0001_initial.sql` and `section1/migrations/0001_initial.sql` being the same file. The seven open questions are questions only; none asserts a posture or a decision. No tests apply and no negative controls apply (document only).

## Notable inputs (no verdicts)

- `HARNESS_PILOT_TEAMS` unset/empty parses to an empty allowlist and `pilot_allowed()` returns True for every team (`collab.py:80-86`).
- Team/member removal is a soft `removed_at` column (`section1/migrations/0082_team_member_soft_remove.sql:5-10`) and session auth is refused (`auth.py:124-131`); project/run rows keep their team FK (`0001_initial.sql:66-73,142`) and no collab/participation handler deletes run data when a seat changes (`participation.py:157-188`).
- Digest computed at `collab.py:95-102,922,1063`; verified at `collab.py:1121-1129,1134-1135,1184-1190`.
- Mention existence disclosure path: invalid ids dropped indistinguishably (`discussion.py:396-413`), valid ids produce an inbox row (`discussion.py:232-253`) and a display name (`discussion.py:448-451`), with `ignoredMentions` observable at `discussion.py:573`.
- Per-IP limits exist only for nine collab mutation templates (`delivery.py:206-217`, wired at `services.py:462-467`); presence/participation/discussion/notify have no entry in that registry.

## Least sure of

Whether the claim count should include all 51 Table A rows or only the 16 numbered facts; both numbers are printed so a reviewer can use either convention.
