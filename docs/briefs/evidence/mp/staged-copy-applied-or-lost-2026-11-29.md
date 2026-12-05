# A missing staged copy: applied or lost? — 2026-11-29 (X1)

Snapshot `9fdf62b5` (imports verified inside it). Draft `test_mp_staged_copy_cases.py`: **6 passed twice** (1.06 s, 0.95 s) in the snapshot's **section4 venv**. `test_mp_staged_copy_cases_diff.py` run in two other snapshots (W1 diff, alternative diff). Real staging/apply routes; only the V1 `Injector` and hand deletion/write of staged files are doubles. No production edit; no ruling.

## The four states (printed facts)
| Case | How reached | manifest | staged files | target a / b | baseline a / b | approval row | pending_groups / POST staged / GET approvals |
|-|-|-|-|-|-|-|-|
| A | copymode#2 injection after approval | a,b | `b` | new / new | new / old | `executing`, paths [a,b], group digest | RAISES FileNotFoundError / RAISES / 200, 1 row |
| B | clean stage, delete `staged/files/b` by hand, no apply | a,b | `a` | old / old | old / old | `pending`, paths [a,b] | same three answers |
| C | approve, then delete `staged/files/b` | a,b | `a` | old / old | old / old | `approved`, paths [a,b] | same three answers |
| D | hand-written manifest entry `c` never staged | a,b,c | `a,b` | old / old / none | old / old / none | `pending`, paths [a,b] | same three answers |

D is **not reachable through routes alone**: `stage()` writes a staged copy before adding a manifest entry (`staging.py:231-250`) and `apply_group()` removes both together (`:315-320`). Only an external write creates it; it is included as a synthetic case.

## (1) Is there a per-path fact that distinguishes landed from lost?
**No.** Manifest entries have exactly the keys `{action, kind}` — no hash, no per-path content digest. The approval view has one group-level `digest` plus `id, runId, action, paths, summary, diff, state, requester, decidedBy, decidedAt, outcome, expiresAt, plain, decisionGrid, riskTier` — no per-path hash. In A the baseline was already advanced to the landed bytes by `apply_group` (`staging.py:305-314` copies target→baseline), and in B/C `stage()` restored the target to baseline; so target-vs-baseline is equal in both "landed" (a in A) and "lost" (b in B/C) cases. The pinned test asserts this directly.

## (2) W1 diff applied in `/private/tmp/hy4-b19/snap2` (text only, not recommended)
```diff
@@
         paths = sorted(p for p, m in manifest.items() if m["action"] == action)
+        if action == "modify":
+            paths = [p for p in paths if (staged / "files" / p).is_symlink()
+                     or (staged / "files" / p).exists()]  # W1-DIFF
         if not paths:
```
| Case | New approvals after POST staged/approvals | What is silently dropped |
|-|-|-|
| A | old `executing` [a,b] + new `pending` **[b]** | a — but a had landed, so the drop matches reality |
| B | old `invalidated` [a,b] + new `pending` **[a]** | **b — lost before landing; the change vanishes with no error** |
| C | old `invalidated` [a,b] + new `pending` **[a]** | **b — same fail-open, after approval** |
| D | one `pending` [a,b] | c — the never-staged entry, correctly ignored |
| healthy | one `pending` [a,b] | nothing; unchanged |

Pin result: `3 failed, 2 passed` twice — D and healthy pass, A/B/C fail because two approval rows now exist. The pinned file passes **only while the defect exists** (10 of 11 tests fail with the diff in batch 18); it is a pin of current behaviour, not a test of a desired fix.

## (3) Alternative diff (text only, `/private/tmp/hy4-b19/snap3`, not recommended)
Passes the workspace into `_groups` and skips a missing staged copy only when `target != baseline`:
```diff
+    workspace: str | None = None,          # in _groups(...) and pending_groups(...)
+        if action == "modify" and workspace is not None:
+            def landed(p):
+                if (staged / "files" / p).is_symlink() or (staged / "files" / p).exists():
+                    return True
+                t, b = Path(workspace) / p, baseline / p
+                if not (t.is_symlink() or t.exists()):
+                    return False
+                if b.is_symlink() or b.exists():
+                    return _read_staged(t) != _read_staged(b)
+                return True
+            paths = [p for p in paths if landed(p)]  # ALT-DIFF
+    groups = await asyncio.to_thread(staging.pending_groups, runId, cfg[0], cfg[1](runId))  # api.py
```
**A–D outcomes are byte-for-byte the same as the W1 diff**: `3 failed, 2 passed` twice; A→[b], B→[a], C→[a], D→[a,b], healthy→[a,b]. It still gets A wrong (drops the landed a, because its baseline was advanced to the landed bytes) and B/C wrong (drops the lost b, because `stage()` had restored the target to baseline). The "target differs from baseline" test cannot distinguish the two states from inside `pending_groups`.

## Negative controls (snapshot copy, restored byte-identically)
| # | file | old → new | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | staging.py | `        paths = sorted(...)` → add skip-missing filter `# MUTATION-X1-1` | 1 | `4 failed, 2 passed` | unpatched code does **not** silently drop case B's lost file |
| 2 | staging.py | `return json.loads(f.read_text()) if f.exists() else {}` → `return {}  # MUTATION-X1-2` | 1 | `5 failed, 1 passed` | the on-disk manifest carries the stale entry |
| 3 | api.py | pending_groups call → try/except FileNotFoundError `# MUTATION-X1-3` | 1 | `4 failed, 2 passed` | the staged route raises in all four cases |
| 4 | staging.py | `            "kind": change.kind,` → plus `"sha": "x",  # MUTATION-X1-4` | 1 | `5 failed, 1 passed` | the manifest has no per-path hash |
| 5 | staging.py | `                shutil.copy2(target, stage_file)` → `pass  # MUTATION-X1-5` | 1 | `6 failed` | healthy stage still files one approval for both paths |
Control 5 is the case the fix must NOT change. All restores printed `IDENTICAL` via `cmp`.
