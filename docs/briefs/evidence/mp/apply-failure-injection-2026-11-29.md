# Apply failure injection inside the real `apply_group` — 2026-11-29 (U1)

Snapshot `e92fd5a6`. Draft `test_mp_apply_failure_injection.py`: **43 passed** twice (zero warnings).
No stub of `staging.py`: the module is real, the approval routes are real, and only the stdlib
outside-world calls `Path.unlink`, `Path.mkdir`, `Path.write_bytes`, `shutil.copymode`, `shutil.copy2`
are wrapped by one injector at a time (`os.symlink` and `shutil.copy2` are listed but a symlink path
would need a different group; copy2 is covered). The injector is armed only after the approval exists.
Each row of the table is pinned by `test_full_post_injection_state_is_pinned` (22 rows) or by the
15 earlier hash pins. Hash legend: `50395184`=a-old, `f30115c0`=b-old, `d9087670`=a-new,
`f4fd4c7a`=b-new, `MISSING`=file absent. Every hash is sha256[:8] of the actual bytes.

Call order (staging.py:296-319), per file, for a modify group: `tpath.unlink` (:299),
`tpath.parent.mkdir` (:301), `tpath.write_bytes` (:306), `shutil.copymode` (:307), `base.unlink`
(:310), `base.parent.mkdir` (:312), `shutil.copy2` (:316), then `manifest.pop` (:317) and `src.unlink`
(:319). A delete group has NO staged file (stage() never copies a deleted file), so it has only
`unlink#1..4`: a target, a baseline, b target, b baseline. `unlink#5/#6` never fire — pinned as
rows where the apply completes 200 with `applied 2 file(s)`.

## Table: injection point x file x resulting state

| Injection | File | Target a | Target b | Baseline a | Baseline b | Staged a | Staged b | Manifest on disk | Approval state / outcome | HTTP | Regeneration | Loss / half-write |
|-|-|-|-|-|-|-|-|-|-|-|-|-|
| unlink#1 | modify | a-old | b-old | a-old | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | safe (baseline restored) |
| unlink#2 | modify | a-new | b-old | a-old | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | HALF: a landed, b not |
| unlink#3 | modify | a-new | b-old | a-new | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | NEW pending row; executing row left live | HALF: a landed, b not |
| unlink#4 | modify | a-new | b-old | a-new | b-old | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | HALF: target landed, stale manifest |
| unlink#5 | modify | a-new | b-new | a-new | b-old | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | HALF: target landed, stale manifest |
| unlink#6 | modify | a-new | b-new | a-new | b-new | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | HALF: target landed, stale manifest |
| mkdir#1 | modify | MISSING | b-old | a-old | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | TARGET LOST (unlinked before write) |
| mkdir#2 | modify | a-new | b-old | MISSING | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | NEW pending row; executing row left live | baseline LOST; target landed |
| mkdir#3 | modify | a-new | MISSING | a-new | b-old | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | TARGET LOST (unlinked before write) |
| mkdir#4 | modify | a-new | b-new | a-new | MISSING | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | baseline LOST; target landed |
| write_bytes#1 | modify | MISSING | b-old | a-old | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | TARGET LOST (unlinked before write) |
| write_bytes#2 | modify | a-new | MISSING | a-new | b-old | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | TARGET LOST (unlinked before write) |
| copymode#1 | modify | a-new | b-old | a-old | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | HALF: bytes landed, mode not copied |
| copymode#2 | modify | a-new | b-new | a-new | b-old | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | HALF: bytes landed, mode not copied, stale manifest |
| copy2#1 | modify | a-new | b-old | MISSING | b-old | a-new | b-new | a,b | executing / None | none (OSError escapes TestClient) | NEW pending row; executing row left live | baseline LOST; target landed |
| copy2#2 | modify | a-new | b-new | a-new | MISSING | MISSING | b-new | a,b | executing / None | none (OSError escapes TestClient) | pending_groups() raises FileNotFoundError | baseline LOST; target landed |
| unlink#1 | delete | a-old | b-old | a-old | b-old | MISSING | MISSING | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | safe: no target touched |
| unlink#2 | delete | MISSING | b-old | a-old | b-old | MISSING | MISSING | a,b | executing / None | none (OSError escapes TestClient) | reuses the stuck executing row | HALF: target deleted, baseline still present |
| unlink#3 | delete | MISSING | b-old | MISSING | b-old | MISSING | MISSING | a,b | executing / None | none (OSError escapes TestClient) | NEW pending row; executing row left live | HALF: a target+baseline deleted, b intact |
| unlink#4 | delete | MISSING | MISSING | MISSING | b-old | MISSING | MISSING | a,b | executing / None | none (OSError escapes TestClient) | NEW pending row; executing row left live | HALF: both targets deleted, b baseline kept |
| unlink#5 | delete | MISSING | MISSING | MISSING | MISSING | MISSING | MISSING | empty | completed / applied 2 file(s) | 200 | none (no groups left) | no injection fired; clean completed apply |
| unlink#6 | delete | MISSING | MISSING | MISSING | MISSING | MISSING | MISSING | empty | completed / applied 2 file(s) | 200 | none (no groups left) | no injection fired; clean completed apply |

Notes on the table:

1. **The target is unlinked before it is written** (staging.py:298-299 before :306). Injections at
   `mkdir#1`, `mkdir#3`, `write_bytes#1` and `write_bytes#2` leave the target file absent. That is a
   real data-loss window, not a ruled defect: whether `apply_group` should be atomic is an OPEN
   QUESTION for a person.
2. The on-disk manifest is written only once, at staging.py:320. Every aborted apply therefore leaves
   BOTH entries in `manifest.json` even when `manifest.pop` already ran in memory. Once a staged file
   has been consumed (`staged a` = `MISSING`), `pending_groups()` reads that stale entry and raises
   `FileNotFoundError` from `_read_staged` (staging.py:177, 197, 213) — see rows `unlink#4..6`,
   `mkdir#3..4`, `write_bytes#2`, `copymode#2`, `copy2#2`.
3. The approval row stays `executing` with `outcome=None` on every injected failure: `api.py:1394-1402`
   catches only `staging.StagingError`, and an injected `OSError` escapes the TestClient portal, so
   there is no HTTP response at all.
4. Regeneration via `collab.ensure_staged_approvals` (collab.py:1497-1566) has three outcomes. When the
   digest is unchanged it **reuses** the still-live `executing` row (:1518, :1523-1526). When the
   manifest digest changes but both staged files still exist it files a **new pending** row, and the
   old `executing` row is left alone because the invalidating UPDATE (:1529-1532) covers only
   `pending`/`approved`. When a staged file is gone it cannot even compute the groups.
5. The action-mismatch guard at staging.py:266-267 has its own message, and a negative control that
   removes it makes `test_action_mismatch_is_refused_with_its_own_message` fail with the *later*
   check's message, `staged content no longer matches the approved proposal` (staging.py:280-281).
   That later check is what makes the guard redundant in effect: `_groups` (:187-207) cannot build a
   `delete` group from paths whose manifest action is `modify`, so `current` is empty and :280 refuses.
   The guard is kept because it names the exact mistake; removing it changes only the message.

## Open question only

Should `apply_group` be atomic (all-or-nothing per group), or is a partially landed group with an
`executing` approval acceptable? No ruling is made here.
