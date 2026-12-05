# hy4 batch 10 hand-back — N1 (triage the five xfails)

## Assumptions

Snapshot `0c5a064b` (`0c5a064b Merge pull request #37 from mubasharali24428-crypto/claude/project-thread-97hh2d`); import check gave `/private/tmp/hy4-b10/snap/section4/src/harness_orchestrator/__init__.py`. Git history was read only with `git blame -L` / `git log -L` / `git show` on the main checkout. Reviewer correction carried: `validate_paths` is lexical, so "symlink segment" is not a defect; only duplicates/case variants remain an open design question. No fix, no ruling.

Plan: 1. locate the five xfails -> verify: 5 rows. 2. read code + history -> verify: each row has file:line or commit hash. 3. compare the denial-audit policy text -> verify: scope question recorded. No negative controls apply (read-only).

## Status / duration

DONE. 2026-11-28 21:49–21:51 PKT (~00:02).

## Files written

- `docs/briefs/evidence/mp/xfail-triage-2026-11-28.md`

## Result

5 rows. Classifications: observe `ROLE_CHANGED` UNKNOWN (leans accidental); participate `ROLE_CHANGED` UNKNOWN (leans accidental); heartbeat `NOT_PARTICIPANT` DELIBERATE (documented at `docs/presence.md:77`); `validate_paths[symlink_segment]` DELIBERATE/not-a-defect (contract at `docs/collaboration-contract.md:57`, sandbox owns resolution at `docs/sandbox-isolation.md:13`); `validate_paths[dupes_case]` UNKNOWN/open design question.

Policy-scope finding: `docs/briefs/collab-denial-audit-matrix.md:5` says "every refused collaboration request… writes exactly one audit row", but its route table is collab-only (`:1,11`) and the security review narrows it to "the 15 collab routes" (`docs/briefs/security-review-collab.md:55`). Whether participation/presence are in scope is a person's decision.

Opened commits: `fb3de50e` (lane P introduction, via `git show --stat`), `bed15352` (collab backend, via `git show … | grep`), `7fd8f88f` (via `git log -L`).

## Least sure of

Whether the two `ROLE_CHANGED` rows should be called UNKNOWN or accidental: no document excludes them from auditing, but I found no explicit decision either, so I recorded UNKNOWN with the leaning stated.
