Assumptions:
- Base: `docs/decisions/2026-11-28-multiplayer-open-questions-DRAFT.md`; evidence and drafts under `docs/briefs/evidence/mp/` from batches 9–19. Pin `9fdf62b5` (HEAD confirmed).
- All runs are in throwaway snapshots under `/private/tmp/hy4-b20/y3/`, made with `git -C "$REPO" archive 9fdf62b5 | tar -x -C <dir>`; every option diff was applied to a FRESH snapshot, never stacked, and imports were verified to start in the snapshot via PYTHONPATH.
- Drafts are copied from the MAIN checkout into snapshot test dirs to run; production code in MAIN was never edited. No docker, no postgres, no deploys, no secrets, no browser, $0 spend.
- "Flip" = a pinned test that passed (or a strict xfail that passed) at the pin and FAILS under the option diff. Flips in `test_mp_*.py` are MY drafts (they pin today's behaviour on purpose). Flips in any other `test_*.py` are in the repository tree and are REAL CONFLICTS, flagged as such.
- Doc-only options change no runtime code: their diff touches documentation, the focused run reports 0 flips. No counts are invented; anything not applied or not run would carry NEEDS-REVIEWER-RUN.
- Every diff below is text-only, printed in full, and lists every file it touches.

1. Read the base draft, all `docs/briefs/evidence/mp/*.md` and `test_mp_*.py` drafts -> verify: pinned test FILE + TEST NAME located for all eleven questions.
2. Create snapshot `y3/base` from the pin -> verify: `git archive | tar` exit 0 and each section's own venv resolves against the snapshot.
3. Baseline each focused draft set (drafts + touched module's repo test file) -> verify: baselines green (e.g. 11 passed/3 xfailed, 19 passed, 13 passed, 17 passed).
4. For each option: exact text mutation, uniqueness = 1, apply to a fresh snapshot, run focused tests -> verify: `COUNT ... 1`, exact command, last pytest line.
5. For the two CONTROL rows (7 and 11): re-apply, named flip, edit-tool revert, re-run -> verify: `FAILED` line, `cmp: IDENTICAL` against the `.mine` copy, and the test passing again.
6. Final guard -> verify: `git -C "$REPO" status --porcelain | grep -E '/src/|section[0-9]+/tests/'` is empty.

---

## Row 1 — audit scope for refusals

**Question.** Should the denial-audit policy cover participation `ROLE_CHANGED` races and presence heartbeat `NOT_PARTICIPANT` / `PRESENCE_DISABLED` refusals, and if so which ones?

**Today's behaviour.** Those refusals write no audit row, pinned by `test_mp_denial_gaps.py::test_observe_role_changed_race_audit_gap`, `::test_participate_role_changed_race_audit_gap` and `::test_heartbeat_non_participant_audit_gap` (strict xfails).

**Options.**
1. Audit all three refusal shapes.
2. Audit only the two participation role-change races; leave heartbeat refusals unaudited by design.
3. Change only the policy documentation; no runtime audit behaviour changes.

### Option 1 — audit all three
(a) Diff (files touched: `section4/src/harness_orchestrator/participation.py`, `section4/src/harness_orchestrator/presence.py`):
```diff
--- a/section4/src/harness_orchestrator/participation.py
+++ b/section4/src/harness_orchestrator/participation.py
@@
-        if res.rowcount != 1:  # lost a race with a leader change
-            raise err(409, "ROLE_CHANGED", "your role changed; retry")
+        if res.rowcount != 1:  # lost a race with a leader change
+            await audit(db, actor, "authz.denied", "agent_run", runId,
+                        {"reason": "ROLE_CHANGED", "status": 409, "attempt": "observe"})
+            await db.commit()
+            raise err(409, "ROLE_CHANGED", "your role changed; retry")
@@
-        if res.rowcount != 1:
-            raise err(409, "ROLE_CHANGED", "your role changed; retry")
+        if res.rowcount != 1:
+            await audit(db, actor, "authz.denied", "agent_run", runId,
+                        {"reason": "ROLE_CHANGED", "status": 409, "attempt": "participate"})
+            await db.commit()
+            raise err(409, "ROLE_CHANGED", "your role changed; retry")
--- a/section4/src/harness_orchestrator/presence.py
+++ b/section4/src/harness_orchestrator/presence.py
@@
-from harness_orchestrator.api import RequirePrincipal, _authz_dep
+from harness_orchestrator import collab
+from harness_orchestrator.api import RequirePrincipal, _authz_dep
@@
-            raise err(409, "PRESENCE_DISABLED", "your organization has turned presence off")
+            await collab.audit_denial(lambda: factory()(), actor, runId, "heartbeat", "PRESENCE_DISABLED", 409)
+            raise err(409, "PRESENCE_DISABLED", "your organization has turned presence off")
@@
-            raise err(409, "NOT_PARTICIPANT", "join the run before sending presence")
+            await collab.audit_denial(lambda: factory()(), actor, runId, "heartbeat", "NOT_PARTICIPANT", 409)
+            raise err(409, "NOT_PARTICIPANT", "join the run before sending presence")
```
(b) `cd opt-r1a1 && PYTHONPATH=<snap>/contracts/src:<snap>/section1/src:<snap>/section4/src <section4 venv>/python -m pytest <snap>/section4/tests/unit/test_mp_denial_gaps.py <snap>/section4/tests/unit/test_participation.py <snap>/section4/tests/unit/test_presence.py -q -p no:cacheprovider --basetemp=<snap>/bt`. Last line: `4 failed, 43 passed in 2.63s`. Flips: 3 MY DRAFTS (`test_mp_denial_gaps.py::test_observe_role_changed_race_audit_gap`, `::test_participate_role_changed_race_audit_gap`, `::test_heartbeat_non_participant_audit_gap`) and 1 REAL CONFLICT `test_participation.py::test_leave_deletes_row_presence_and_pending_handoff_then_rejoin_restores` (the added heartbeat row changes the exact audit sequence it asserts).
(c) Files touched: the two files in (a).

### Option 2 — participation races only
(a) Diff (files touched: `section4/src/harness_orchestrator/participation.py`):
```diff
--- a/section4/src/harness_orchestrator/participation.py
+++ b/section4/src/harness_orchestrator/participation.py
@@
-        if res.rowcount != 1:  # lost a race with a leader change
-            raise err(409, "ROLE_CHANGED", "your role changed; retry")
+        if res.rowcount != 1:  # lost a race with a leader change
+            await audit(db, actor, "authz.denied", "agent_run", runId,
+                        {"reason": "ROLE_CHANGED", "status": 409, "attempt": "observe"})
+            await db.commit()
+            raise err(409, "ROLE_CHANGED", "your role changed; retry")
@@
-        if res.rowcount != 1:
-            raise err(409, "ROLE_CHANGED", "your role changed; retry")
+        if res.rowcount != 1:
+            await audit(db, actor, "authz.denied", "agent_run", runId,
+                        {"reason": "ROLE_CHANGED", "status": 409, "attempt": "participate"})
+            await db.commit()
+            raise err(409, "ROLE_CHANGED", "your role changed; retry")
```
(b) Same command shape in `opt-r1a2`. Last line: `2 failed, 44 passed, 1 xfailed in 2.76s`. Flips (both MY DRAFTS): `test_mp_denial_gaps.py::test_observe_role_changed_race_audit_gap`, `::test_participate_role_changed_race_audit_gap`. No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/participation.py`.

### Option 3 — documentation only
(a) Diff (files touched: `docs/presence.md`):
```diff
--- a/docs/presence.md
+++ b/docs/presence.md
@@
-name, so it is logged as `participant.joined` with before/after roles. Heartbeats are not audited.
+name, so it is logged as `participant.joined` with before/after roles. Heartbeats are not audited. Participation role-change refusals and heartbeat refusals are outside the collab denial-audit policy and write no audit row.
```
(b) `opt-r1a3`, `test_mp_denial_gaps.py` only. Last line: `11 passed, 3 xfailed in 1.11s`. Flips: none.
(c) Files touched: `docs/presence.md`.

**What is NOT answered by the options.** Which audit action name a race refusal should carry (`authz.denied` vs `participant.joined` with before/after), whether the 120/minute denial cap and swallowed audit-write failure are acceptable at heartbeat volume, and whether NULL `actor_member_id` for system/removed actors is admissible evidence — policy calls.

---

## Row 2 — path normalization in staging

**Question.** Should duplicate and case-variant proposal paths be rejected, normalized before hashing, or kept as distinct digest inputs?

**Today's behaviour.** They are accepted and hash as distinct inputs, pinned by `test_mp_approval_adversarial.py::test_validate_paths_aliasing_shapes_unrejected[dupes_case]` (strict xfail) and `test_mp_digest_properties.py::test_path_order_is_ignored_but_duplicates_are_not`.

**Options.**
1. Reject duplicates and case variants at validation time with `BAD_PATHS`.
2. Normalize (dedupe + casefold) before hashing, keeping originals for display.
3. Keep the current lexical rule and document it.

### Option 1 — reject
(a) Diff (files touched: `section4/src/harness_orchestrator/collab.py`):
```diff
--- a/section4/src/harness_orchestrator/collab.py
+++ b/section4/src/harness_orchestrator/collab.py
@@
-    return paths
+    folded = [p.casefold() for p in paths]
+    if len(set(folded)) != len(folded):
+        raise CollabError(422, "BAD_PATHS", "paths must be unique (case-insensitive)")
+    return paths
```
(b) `opt-r2b1`: pytest on `test_mp_approval_adversarial.py test_mp_digest_properties.py test_collab_contract.py`. Last line: `1 failed, 67 passed, 1 xfailed in 9.38s`. Flip (MY DRAFT): `test_mp_approval_adversarial.py::test_validate_paths_aliasing_shapes_unrejected[dupes_case]` (strict XPASS). No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/collab.py`.

### Option 2 — normalize before hashing
(a) Diff (files touched: `section4/src/harness_orchestrator/collab.py`):
```diff
--- a/section4/src/harness_orchestrator/collab.py
+++ b/section4/src/harness_orchestrator/collab.py
@@
-    parts = {"a": action, "p": sorted(paths), "d": diff}
+    parts = {"a": action, "p": sorted({p.casefold() for p in paths}), "d": diff}
```
(b) `opt-r2b2`, same command shape. Last line: `2 failed, 65 passed, 2 xfailed in 6.15s`. Flips (MY DRAFTS): `test_mp_digest_properties.py::test_5000_seeded_tuples_do_not_collide`, `::test_path_order_is_ignored_but_duplicates_are_not`. No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/collab.py`.

### Option 3 — document current rule
(a) Diff (files touched: `docs/collaboration-contract.md`):
```diff
--- a/docs/collaboration-contract.md
+++ b/docs/collaboration-contract.md
@@
-summary/diff 422 `BAD_PROPOSAL`; paths are validated (422 `BAD_PATHS`: relative only, no `..`, no NUL, no backslash, at most 100 of at most 512 characters).
+summary/diff 422 `BAD_PROPOSAL`; paths are validated (422 `BAD_PATHS`: relative only, no `..`, no NUL, no backslash, at most 100 of at most 512 characters). Duplicates and case variants remain distinct digest inputs; symlink resolution is the sandbox layer's job.
```
(b) `opt-r2b3`. Last line: `21 passed, 2 xfailed in 2.18s`. Flips: none.
(c) Files touched: `docs/collaboration-contract.md`.

**What is NOT answered by the options.** Whether case-insensitive filesystems are in scope at all, what happens to an already-filed digest if normalization changes, and whether a new stable sub-code is needed for the reject case — product calls.

---

## Row 3 — pilot-flag coverage and fail-open values

**Question.** Should participation/presence/notify routes honour `HARNESS_PILOT_TEAMS`, and which env values mean "no list" (fail open)?

**Today's behaviour.** Only collab/discussion gate on the flag; unset/empty/comma-only values let every team through and ids are case-sensitive comma-only, pinned by `test_mp_flag_bypass_pins.py::test_presence_family_on_own_team_with_excluding_allowlist_pin` and `test_mp_flag_failopen_pins.py::test_pilot_allowed_unset_opens_every_team_pin`.

**Options.**
1. Extend the pilot gate to participation and heartbeat routes.
2. Treat an unset/empty list as "no team allowed" (fail closed).
3. Accept case-insensitive ids and space-separated lists.

### Option 1 — extend gate to two routes
(a) Diff (files touched: `section4/src/harness_orchestrator/participation.py`, `section4/src/harness_orchestrator/presence.py`):
```diff
--- a/section4/src/harness_orchestrator/participation.py
+++ b/section4/src/harness_orchestrator/participation.py
@@
-from harness_orchestrator import presence
+from harness_orchestrator import api, presence
@@
-    """Watch without taking part: participant -> observer."""
+    """Watch without taking part: participant -> observer."""
+    api._pilot_gate(actor)
--- a/section4/src/harness_orchestrator/presence.py
+++ b/section4/src/harness_orchestrator/presence.py
@@
-from harness_orchestrator.api import RequirePrincipal, _authz_dep
+from harness_orchestrator.api import RequirePrincipal, _authz_dep, _pilot_gate
@@
-async def heartbeat(runId: str, req: HeartbeatRequest, actor: RunGuard) -> dict[str, Any]:
+async def heartbeat(runId: str, req: HeartbeatRequest, actor: RunGuard) -> dict[str, Any]:
+    _pilot_gate(actor)
```
(b) `opt-r3c1`: `test_mp_flag_bypass_pins.py test_mp_flag_failopen_pins.py test_participation.py test_presence.py`. Last line: `2 failed, 117 passed in 5.14s`. Flips (MY DRAFTS): `test_mp_flag_bypass_pins.py::test_presence_family_on_own_team_with_excluding_allowlist_pin[observe]`, `[heartbeat]`. No repository-tree flip.
(c) Files touched: the two files in (a).

### Option 2 — fail closed on empty list
(a) Diff (files touched: `section4/src/harness_orchestrator/collab.py`):
```diff
--- a/section4/src/harness_orchestrator/collab.py
+++ b/section4/src/harness_orchestrator/collab.py
@@
-    return not allow or team_id in allow
+    if not allow:
+        return False
+    return team_id in allow
```
(b) `opt-r3c2`: `test_mp_flag_bypass_pins.py test_mp_flag_failopen_pins.py test_collab_contract.py`. Last line: `58 failed, 74 passed in 6.42s`. Flips: 14 MY DRAFTS in `test_mp_flag_failopen_pins.py` — `test_pilot_allowed_value_table_pin[empty|space|comma|space_comma_space]`, `test_pilot_allowed_unset_opens_every_team_pin`, `test_collab_route_follows_value_table_pin[empty|comma|space_comma_space|case_mismatch|space_separated|trailing_comma]`, `test_discussion_route_follows_value_table_pin[empty|comma|space_comma_space]` — and 44 REAL CONFLICTS in repository-tree `test_collab_contract.py`: `test_every_state_and_action_pair_follows_the_table[...]` for pending/approved/rejected/expired/invalidated/executing/completed/failed × 5 actions plus `test_redirect_rules_empty_content_viewers_and_writers_who_never_joined`, `test_proposal_rules_empty_summary_viewers_and_writers_who_never_joined`, `test_only_the_requester_may_amend_and_only_the_requester_or_leader_may_execute`, `test_handoff_states_pending_then_cancelled_by_release_or_rejected_by_takeover`.
(c) Files touched: `section4/src/harness_orchestrator/collab.py`.

### Option 3 — case-insensitive / space-separated ids
(a) Diff (files touched: `section4/src/harness_orchestrator/collab.py`):
```diff
--- a/section4/src/harness_orchestrator/collab.py
+++ b/section4/src/harness_orchestrator/collab.py
@@
-    allow = {x.strip() for x in os.environ.get(PILOT_TEAMS_ENV, "").split(",") if x.strip()}
-    return not allow or team_id in allow
+    allow = {x.strip().casefold() for x in re.split(r"[,\s]+", os.environ.get(PILOT_TEAMS_ENV, "")) if x.strip()}
+    return not allow or team_id.casefold() in allow
```
(b) `opt-r3c3`, same command shape. Last line: `6 failed, 126 passed in 7.95s`. Flips (MY DRAFTS): `test_mp_flag_failopen_pins.py::test_pilot_allowed_value_table_pin[case_mismatch|space_separated]`, `::test_collab_route_follows_value_table_pin[case_mismatch|space_separated]`, `::test_discussion_route_follows_value_table_pin[case_mismatch|space_separated]`. No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/collab.py`.

**What is NOT answered by the options.** Whether notify's own-row mutations should be pilot-gated at all, how an operator rollout/backout value should be represented (today's `__rolled_back__` placeholder), and whether shipped compose should pass the flag — product/ops calls.

---

## Row 4 — lease release at member removal

**Question.** Should removing a team member immediately release their control lease (and cancel their handoff), or leave the TTL to do it?

**Today's behaviour.** The lease, leader role and pending handoff survive removal until the 900 s TTL lapses, pinned by `test_mp_member_removal_live_run.py::test_removed_leader_is_still_listed_as_leader_until_the_lease_lapses`.

**Options.**
1. Delete the lease and demote the leader at removal.
2. Cancel a handoff offered to the removed user at removal, keep the lease.
3. Keep TTL-based release and document it.

### Option 1 — release lease at removal
(a) Diff (files touched: `section1/src/harness_identity/memberships.py`):
```diff
--- a/section1/src/harness_identity/memberships.py
+++ b/section1/src/harness_identity/memberships.py
@@
         await db.execute(text(
             "UPDATE team_members SET removed_at = :n, removed_user_id = user_id, user_id = NULL"
             f" WHERE {where}"), bind)
+        await db.execute(text("DELETE FROM control_leases WHERE holder_user_id = :u"), {"u": user_id})
+        await db.execute(text("UPDATE run_participants SET role = 'participant' WHERE user_id = :u AND role = 'leader'"), {"u": user_id})
```
(b) `opt-r4d1`: `test_mp_member_removal_live_run.py test_control.py`. Last line: `5 failed, 73 passed in 6.67s`. Flips (MY DRAFTS): `test_mp_member_removal_live_run.py::test_soft_remove_nulls_the_seat_and_nothing_else`, `::test_removed_leader_is_still_listed_as_leader_until_the_lease_lapses`, `::test_removed_leader_blocks_decisions_for_the_whole_lease_ttl_then_the_run_frees_itself`, `::test_removed_leaders_pending_handoff_is_cancelled_when_the_lease_lapses`, `::test_a_removed_leader_who_is_seated_again_before_the_lease_lapses_is_leader_again`. No repository-tree flip.
(c) Files touched: `section1/src/harness_identity/memberships.py`.

### Option 2 — cancel handoff only
(a) Diff (files touched: `section1/src/harness_identity/memberships.py`):
```diff
--- a/section1/src/harness_identity/memberships.py
+++ b/section1/src/harness_identity/memberships.py
@@
         await db.execute(text(
             "UPDATE team_members SET removed_at = :n, removed_user_id = user_id, user_id = NULL"
             f" WHERE {where}"), bind)
+        await db.execute(text("UPDATE run_handoffs SET state = 'cancelled', decided_at = :n WHERE to_user_id = :u AND state = 'pending'"), {"u": user_id, "n": now_utc()})
```
(b) `opt-r4d2`, same command shape. Last line: `1 failed, 77 passed in 6.81s`. Flip (MY DRAFT): `test_mp_member_removal_live_run.py::test_handoff_offered_to_a_removed_user_blocks_new_handoffs_until_the_lease_lapses`. No repository-tree flip.
(c) Files touched: `section1/src/harness_identity/memberships.py`.

### Option 3 — documentation only
(a) Diff (files touched: `docs/control.md`):
```diff
--- a/docs/control.md
+++ b/docs/control.md
@@
-| Release | holder only, voluntary: role back to participant, lease deleted, pending handoff cancelled. The queue head gets first right to `acquire` |
+| Release | holder only, voluntary: role back to participant, lease deleted, pending handoff cancelled. The queue head gets first right to `acquire`. Team removal does not release a lease; it survives until expiry |
```
(b) `opt-r4d3`, `test_mp_member_removal_live_run.py` only. Last line: `12 passed in 2.32s`. Flips: none.
(c) Files touched: `docs/control.md`.

**What is NOT answered by the options.** Who becomes leader after an immediate release (queue head vs free-for-all), what audit action documents an involuntary release, and whether re-seating inside the TTL should silently restore leadership — product calls.

---

## Row 5 — rate-limit coverage

**Question.** Which multiplayer routes carry a per-IP budget, what should the proxy-CIDR env do, and should a broken counter store fail open?

**Today's behaviour.** Only listed collab mutation templates are budgeted (approval poll/POST, participation, presence and discussion are unbounded), the orchestrator ignores `HARNESS_TRUSTED_PROXY_CIDRS`, and a broken store fails open, pinned by `test_mp_limiter_runtime.py::test_posting_approvals_is_not_rate_limited_by_the_ip_limiter` (also `::test_a_private_range_peer_can_choose_its_key_with_x_forwarded_for`, `::test_a_broken_counter_store_fails_open`).

**Options.**
1. Add per-IP budgets for approval POST/poll, participation and heartbeat templates.
2. Make the orchestrator limiter honour the trusted-proxy CIDR env at request time.
3. Fail closed when the counter store errors.

### Option 1 — broaden route coverage
(a) Diff (files touched: `section4/src/harness_orchestrator/delivery.py`):
```diff
--- a/section4/src/harness_orchestrator/delivery.py
+++ b/section4/src/harness_orchestrator/delivery.py
@@
     f"{_P}/leader": 60,
+    f"{_P}/approvals": 60,
+    f"{_P}/participation/observe": 60,
+    f"{_P}/presence/heartbeat": 60,
 }
```
(b) `opt-r5e1`: `test_mp_limiter_runtime.py test_delivery.py`. Last line: `5 failed, 29 passed in 10.74s`. Flips: 4 MY DRAFTS (`test_mp_limiter_runtime.py::test_polling_the_approval_list_is_never_limited`, `::test_posting_approvals_is_not_rate_limited_by_the_ip_limiter`, `::test_other_multiplayer_families_have_no_limiter_entry[participation|presence]`) and 1 REAL CONFLICT `test_delivery.py::test_limits_cover_real_mutation_routes_and_never_a_polled_path`.
(c) Files touched: `section4/src/harness_orchestrator/delivery.py`.

### Option 2 — honour proxy CIDR env
(a) Diff (files touched: `contracts/src/harness_contracts/ratelimit.py`):
```diff
--- a/contracts/src/harness_contracts/ratelimit.py
+++ b/contracts/src/harness_contracts/ratelimit.py
@@
     peer = (peer_addr or "").strip()
+    override = os.environ.get("HARNESS_TRUSTED_PROXY_CIDRS")
+    if override is not None:
+        trusted_proxy_cidrs = tuple(json.loads(override))
     proxies = _parse_cidrs(trusted_proxy_cidrs)
```
(b) `opt-r5e2`, same command shape. Last line: `1 failed, 33 passed in 10.55s`. Flip (MY DRAFT): `test_mp_limiter_runtime.py::test_trusted_proxy_env_var_has_no_effect_on_the_orchestrator_limiter`. No repository-tree flip.
(c) Files touched: `contracts/src/harness_contracts/ratelimit.py`.

### Option 3 — fail closed
(a) Diff (files touched: `contracts/src/harness_contracts/ratelimit.py`):
```diff
--- a/contracts/src/harness_contracts/ratelimit.py
+++ b/contracts/src/harness_contracts/ratelimit.py
@@
-            return True, 0
+            return False, 60
         budget = _effective_limits
```
(b) `opt-r5e3`, same command shape. Last line: `1 failed, 33 passed in 9.97s`. Flip (MY DRAFT): `test_mp_limiter_runtime.py::test_a_broken_counter_store_fails_open`. No repository-tree flip.
(c) Files touched: `contracts/src/harness_contracts/ratelimit.py`.

**What is NOT answered by the options.** Whether a shared NAT should give each authenticated user a separate budget, acceptable budgets for polls, and whether fail-closed may take down login during a DB outage (shipped design deliberately prefers availability) — product calls.

---

## Row 6 — executing approvals recovery path

**Question.** How should an approval left `executing` be recovered after a crash or takeover?

**Today's behaviour.** An executing row still lists as executing after two hours and cannot be re-claimed; X2 shows a landed apply can end with `executing`, empty manifest, no second approval and one `authz.denied` row, pinned by `test_mp_executing_recovery.py::test_listing_still_shows_executing_after_two_hours` and `test_mp_takeover_aftermath.py::test_aftermath`.

**Options.**
1. Let TTL expiry also expire `executing` rows.
2. Catch disk errors in the apply route and complete the row `failed`.
3. Allow the requester/leader to re-claim an `executing` row.

### Option 1 — expire executing rows
(a) Diff (files touched: `section4/src/harness_orchestrator/collab.py`):
```diff
--- a/section4/src/harness_orchestrator/collab.py
+++ b/section4/src/harness_orchestrator/collab.py
@@
-" WHERE run_id = :r AND state = 'pending' AND expires_at <= :now"
+" WHERE run_id = :r AND state IN ('pending','executing') AND expires_at <= :now"
```
(b) `opt-r6f1`: `test_mp_executing_recovery.py test_mp_takeover_aftermath.py test_collab_contract.py`. Last line: `1 failed, 60 passed in 6.86s`. Flip (MY DRAFT): `test_mp_executing_recovery.py::test_listing_still_shows_executing_after_two_hours`. No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/collab.py`.

### Option 2 — broaden apply exception handling
(a) Diff (files touched: `section4/src/harness_orchestrator/api.py`):
```diff
--- a/section4/src/harness_orchestrator/api.py
+++ b/section4/src/harness_orchestrator/api.py
@@
-        except staging.StagingError as e:
-            await collab.complete_approval(f, actor, runId, approvalId, False, str(e))
+        except (staging.StagingError, OSError) as e:
+            await collab.complete_approval(f, actor, runId, approvalId, False, str(e))
```
(b) `opt-r6f2`: `test_mp_apply_path_real.py test_mp_apply_failure_injection.py test_staging_e2e.py`. Last line: `39 failed, 16 passed in 7.38s`. Flips: 39 MY DRAFTS — `test_mp_apply_path_real.py::test_non_staging_error_leaves_row_executing`; `test_mp_apply_failure_injection.py::test_injected_disk_error_leaves_a_pinned_state[unlink#1..6, mkdir#1..4, write_bytes#1..2, copymode#1..2, copy2#1..2]`; `::test_full_post_injection_state_is_pinned[modify-unlink-1..6, modify-mkdir-1..4, modify-write_bytes-1..2, modify-copymode-1..2, modify-copy2-1..2, delete-unlink-1..4]`; `::test_regeneration_files_a_new_pending_row_and_leaves_the_stuck_executing_row_alone[modify-3|delete-3]`. No repository-tree flip. **Same diff as Row 8 option 2; run once here.**
(c) Files touched: `section4/src/harness_orchestrator/api.py`.

### Option 3 — re-claim executing
(a) Diff (files touched: `section4/src/harness_orchestrator/collab.py`):
```diff
--- a/section4/src/harness_orchestrator/collab.py
+++ b/section4/src/harness_orchestrator/collab.py
@@
-                " WHERE id = :i AND state = 'approved' AND digest = :g AND expires_at > :ts"
+                " WHERE id = :i AND digest = :g AND (state = 'executing' OR (state = 'approved' AND expires_at > :ts))"
```
(b) `opt-r6f3`, same command shape as option 1. Last line: `3 failed, 58 passed in 6.94s`. Flips: 2 MY DRAFTS `test_mp_executing_recovery.py::test_claim_again_is_refused_for_every_actor[requester|leader]` and 1 REAL CONFLICT `test_collab_contract.py::test_every_state_and_action_pair_follows_the_table[executing-claim]`.
(c) Files touched: `section4/src/harness_orchestrator/collab.py`.

**What is NOT answered by the options.** Who may recover (requester, new leader, admin), what outcome a recovered row carries when bytes may already have landed, whether a second approval is required, and whether recovery runs at startup or request time — product calls. X2's missing audit row for "files landed" is not supplied by any diff.

---

## Row 7 — presence off and takeover

**Question.** Should a team with presence mode `off` make its lease holder takeable, and is 60 s the right grace?

**Today's behaviour.** Mode `off` returns "unknown", so a connected holder is never takeable, and takeover starts at 60 s since renewal, pinned by `test_mp_control_takeover.py::test_presence_mode_at_the_boundary[off]`.

**Options.**
1. Treat mode `off` as disconnected so the grace applies.
2. Shorten the grace to 30 seconds.
3. Keep both rules and document them.

### Option 1 — mode off becomes takeable (CONTROL ROW)
**Pure deletion of a check: the mode-off condition is forced to `False`, so the early `return None` is never reached.**
(a) Diff (files touched: `section4/src/harness_orchestrator/control.py`):
```diff
--- a/section4/src/harness_orchestrator/control.py
+++ b/section4/src/harness_orchestrator/control.py
@@
-        if mode is not None and mode.mode == "off":
+        if False:  # MODE-OFF-TAKEABLE
```
(b) `opt-r7g1`: `test_mp_control_takeover.py test_control.py`. Last line: `2 failed, 76 passed in 6.56s`. Flips: 1 MY DRAFT `test_mp_control_takeover.py::test_presence_mode_at_the_boundary[off]` and 1 REAL CONFLICT `test_control.py::test_unknown_or_switched_off_presence_is_not_disconnect`.
(c) Files touched: `section4/src/harness_orchestrator/control.py`.

CONTROL evidence (snapshot `control-r7`, `cp control.py control.py.mine`):
- exact old: `        if mode is not None and mode.mode == "off":` ; exact new: `        if False:  # MODE-OFF-TAKEABLE`.
- `grep -cF '        if mode is not None and mode.mode == "off":' control.py` -> `1` before, `1` after revert; `grep -cF '        if False:  # MODE-OFF-TAKEABLE'` -> `0` before, `1` applied, `0` after revert. Both mutations uniqueness = 1.
- applied run: `FAILED section4/tests/unit/test_mp_control_takeover.py::test_presence_mode_at_the_boundary[off]` / `1 failed in 0.94s`.
- reverted with the edit tool; `cmp control.py control.py.mine && echo "cmp: IDENTICAL"` -> `cmp: IDENTICAL`.
- re-run: `1 passed in 0.55s`.

### Option 2 — 30-second grace
(a) Diff (files touched: `section4/src/harness_orchestrator/control.py`):
```diff
--- a/section4/src/harness_orchestrator/control.py
+++ b/section4/src/harness_orchestrator/control.py
@@
-    return timedelta(seconds=max(0, collab._int_env(DISCONNECT_ENV, 60)))
+    return timedelta(seconds=max(0, collab._int_env(DISCONNECT_ENV, 30)))
```
(b) `opt-r7g2`, same command shape. Last line: `3 failed, 75 passed in 7.99s`. Flips: 1 MY DRAFT `test_mp_control_takeover.py::test_grace_boundary_without_presence[59s]` and 2 REAL CONFLICTS `test_control.py::test_disconnected_holder_can_be_taken_over_only_after_the_grace`, `::test_a_renewing_or_present_holder_is_never_taken_over`.
(c) Files touched: `section4/src/harness_orchestrator/control.py`.

### Option 3 — documentation only
(a) Diff (files touched: `docs/control.md`):
```diff
--- a/docs/control.md
+++ b/docs/control.md
@@
-| Disconnect | holder has no unexpired `presence_records` row (`scope_kind='run'`) for the run. Not an automatic release: once the holder is also past a grace period since its last renewal (`HARNESS_CONTROL_DISCONNECT_SECONDS`, default 60) the lease is **takeable** and any eligible engineer/admin may `acquire` it (audited `control.acquired` with `takeover: holder_disconnected`). Presence unknown (table absent, or the team's `team_presence_settings.mode = 'off'`) is never "disconnected" |
+| Disconnect | holder has no unexpired `presence_records` row (`scope_kind='run'`) for the run. Not an automatic release: once the holder is also past a grace period since its last renewal (`HARNESS_CONTROL_DISCONNECT_SECONDS`, default 60) the lease is **takeable** and any eligible engineer/admin may `acquire` it (audited `control.acquired` with `takeover: holder_disconnected`). Presence unknown (table absent, or the team's `team_presence_settings.mode = 'off'`) is never "disconnected"; a team that turns presence off therefore makes a working holder untakeable |
```
(b) `opt-r7g3`, `test_mp_control_takeover.py` only. Last line: `12 passed in 1.92s`. Flips: none.
(c) Files touched: `docs/control.md`.

**What is NOT answered by the options.** Whether a takeover should void/reassign the outgoing holder's pending and executing approvals, and what grace suits a 30 s heartbeat client — product calls.

---

## Row 8 — `apply_group` atomic or not

**Question.** Should a multi-file staged apply be all-or-nothing, and do we accept the X1 ambiguity where a lost staged copy and a landed one look identical?

**Today's behaviour.** `apply_group` writes per path, so an injected disk error leaves partial target/baseline bytes and a stale manifest, and X1 confirms no per-path hash distinguishes landed from lost, pinned by `test_mp_apply_failure_injection.py::test_full_post_injection_state_is_pinned[modify-mkdir-2]` and `test_mp_staged_copy_cases.py::test_no_per_path_hash_anywhere`.

**Options.**
1. Prepare all landed bytes before touching the workspace (temp-and-rename approximation of atomicity).
2. Keep per-path writes; catch broader errors in the apply route and complete the row `failed`. **Same diff as Row 6 option 2; run once there (39 failed), not re-applied.**
3. Keep per-path writes and document the partial state.

### Option 1 — temp-and-rename
(a) Diff (files touched: `section4/src/harness_orchestrator/staging.py`):
```diff
--- a/section4/src/harness_orchestrator/staging.py
+++ b/section4/src/harness_orchestrator/staging.py
@@
-    for p in paths:
-        tpath, src, base = ws / p, staged / "files" / p, baseline / p
-        if tpath.is_symlink() or tpath.exists():
-            tpath.unlink()
+    tmp = staged / "pending-writes"
+    tmp.mkdir(exist_ok=True)
+    for p in paths:  # prepare every landed byte before touching the workspace
+        (tmp / p.replace("/", "_")).write_bytes(snap[p][1])
+    for p in paths:
+        tpath, src, base = ws / p, staged / "files" / p, baseline / p
+        if tpath.is_symlink() or tpath.exists():
+            tpath.unlink()
@@
-                tpath.write_bytes(val)
+                os.replace(tmp / p.replace("/", "_"), tpath)
@@
-        manifest.pop(p, None)
-        if src.is_symlink() or src.exists():
-            src.unlink()
-    (staged / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))
+        manifest.pop(p, None)
+        if src.is_symlink() or src.exists():
+            src.unlink()
+    shutil.rmtree(tmp)
+    (staged / "manifest.json").write_text(json.dumps(manifest, sort_keys=True))
```
(b) `opt-r8h1`: `test_mp_apply_failure_injection.py test_mp_apply_path_real.py test_staging_e2e.py`. Last line: `22 failed, 33 passed in 8.02s`. Flips (MY DRAFTS): `test_mp_apply_failure_injection.py::test_injected_disk_error_leaves_a_pinned_state[mkdir#1..4|write_bytes#1..2]`, `::test_full_post_injection_state_is_pinned[modify-mkdir-1..4|modify-write_bytes-1..2|delete-unlink-1..6]`, `::test_regeneration_files_a_new_pending_row_and_leaves_the_stuck_executing_row_alone[delete-3]`, `test_mp_apply_path_real.py::test_real_delete_lands_and_completes`; and 2 REAL CONFLICTS `test_staging_e2e.py::test_high_impact_delete_is_withheld_then_applied_after_leader_approval`, `::test_done_is_blocked_until_staged_deletion_is_applied`. That is 20 draft flips and 2 repository-tree flips, matching the printed `22 failed`; the untruncated list is in `opt-r8h1/full_output.txt`.
(c) Files touched: `section4/src/harness_orchestrator/staging.py`.

### Option 2 — shared with Row 6
(a) Diff: identical to Row 6 option 2 — `section4/src/harness_orchestrator/api.py`, broaden `except staging.StagingError` to also catch `OSError`. Not reprinted; run once.
(b) Row 6 run: `39 failed, 16 passed in 7.38s` (38 MY DRAFTS, no repo-tree flip). Not re-applied here.
(c) Files touched: `section4/src/harness_orchestrator/api.py`.

### Option 3 — documentation only
(a) Diff (files touched: `docs/collaboration-contract.md`):
```diff
--- a/docs/collaboration-contract.md
+++ b/docs/collaboration-contract.md
@@
-`completed`, `failed`. Every transition is a compare-and-swap `UPDATE`, so racing callers have exactly one winner, and writes one event and one audit row
+`completed`, `failed`. Every transition is a compare-and-swap `UPDATE`, so racing callers have exactly one winner, and writes one event and one audit row. A failed multi-file apply may leave a partial landed state and a stale on-disk manifest.
```
(b) `opt-r8h3`, `test_mp_apply_failure_injection.py` only. Last line: `43 passed in 4.41s`. Flips: none.
(c) Files touched: `docs/collaboration-contract.md`.

**What is NOT answered by the options.** Whether a partial apply must be rolled back or merely marked failed, whether a retry may reuse the same approval digest, and how to distinguish landed from lost bytes (a per-path hash would change the manifest schema and approval view, which no diff here does) — product calls.

---

## Row 9 — leftover rows and the 100-seat cap

**Question.** Should removed members' session/workspace/org rows be kept, deleted, or merely excluded from the 100-seat session cap?

**Today's behaviour.** Dead rows are still listed and still count toward the cap, while X5 shows owner transfer frees the leftover owner row, pinned by `test_mp_session_cap_leftovers.py::test_the_cap_is_100_active_rows_and_a_dead_owner_row_counts` and `test_mp_leftover_digest_followups.py::test_org_linked_owner_transfer_frees_the_leftover`.

**Options.**
1. Exclude rows whose team seat is removed from the cap count.
2. Delete session/workspace leftover rows at removal.
3. Keep counting them and document the owner-transfer route.

### Option 1 — exclude dead rows from cap
(a) Diff (files touched: `section1/src/harness_identity/sessions.py`):
```diff
--- a/section1/src/harness_identity/sessions.py
+++ b/section1/src/harness_identity/sessions.py
@@
-        text("SELECT COUNT(*) FROM session_members WHERE session_id=:s AND status='active'"),
-        {"s": row["id"]})).scalar()
+        text("SELECT COUNT(*) FROM session_members m JOIN team_members t"
+             " ON t.team_id=:team AND t.user_id=m.user_id AND t.removed_at IS NULL"
+             " WHERE m.session_id=:s AND m.status='active'"),
+        {"s": row["id"], "team": row["team_id"]})).scalar()
```
(b) `opt-r9i1`: `test_mp_leftover_caps_real_app.py test_mp_session_cap_leftovers.py test_sessions_core.py`. Last line: `2 failed, 24 passed in 2.70s`. Flips (MY DRAFTS): `test_mp_leftover_caps_real_app.py::test_cap_counts_the_leftover_after_a_real_removal`, `test_mp_session_cap_leftovers.py::test_the_cap_is_100_active_rows_and_a_dead_owner_row_counts`. No repository-tree flip.
(c) Files touched: `section1/src/harness_identity/sessions.py`.

### Option 2 — delete leftovers at removal
(a) Diff (files touched: `section1/src/harness_identity/memberships.py`):
```diff
--- a/section1/src/harness_identity/memberships.py
+++ b/section1/src/harness_identity/memberships.py
@@
         await db.execute(text(
             "UPDATE team_members SET removed_at = :n, removed_user_id = user_id, user_id = NULL"
             f" WHERE {where}"), bind)
+        await db.execute(text("DELETE FROM session_members WHERE user_id = :u"), {"u": user_id})
+        await db.execute(text("DELETE FROM workspace_members WHERE user_id = :u"), {"u": user_id})
```
(b) `opt-r9i2`: same as option 1 plus `test_member_soft_remove.py`. Last line: `13 failed, 5 passed in 3.69s`. Flips: 9 MY DRAFTS (`test_mp_leftover_caps_real_app.py::test_real_team_removal_leaves_rows_in_all_three_scopes`, `::test_reseating_through_real_routes_uses_the_leftover_rows`, `::test_cap_counts_the_leftover_after_a_real_removal`; `test_mp_session_cap_leftovers.py::test_the_cap_is_100_active_rows_and_a_dead_owner_row_counts`, `::test_the_dead_owner_row_cannot_be_removed_but_can_after_a_transfer`, `::test_transfer_to_a_removed_person_is_refused_only_when_their_row_is_not_active`, `::test_dead_rows_are_listed_with_access_lost`, `::test_workspace_last_owner_guard_then_dead_row_can_be_removed`, `::test_re_seating_reactivates_the_old_row_with_the_role_from_the_add`) and 4 REAL CONFLICTS `test_member_soft_remove.py::test_removal_keeps_a_dead_seat_row`, `::test_role_change_on_a_removed_member_is_404`, `::test_removed_admin_does_not_count_as_another_admin`, `::test_a_removed_person_can_be_seated_again`.
(c) Files touched: `section1/src/harness_identity/memberships.py`.

### Option 3 — documentation only
(a) Diff (files touched: `docs/sessions.md`):
```diff
--- a/docs/sessions.md
+++ b/docs/sessions.md
@@
-can be added (422 `NOT_A_TEAM_MEMBER`). A session holds at most 100 active members (409
+can be added (422 `NOT_A_TEAM_MEMBER`). A session holds at most 100 active members (409; rows of removed members still count toward it, and transferring the session owner frees the leftover owner row)
```
(b) `opt-r9i3`, two drafts only. Last line: `13 passed in 1.53s`. Flips: none.
(c) Files touched: `docs/sessions.md`.

**What is NOT answered by the options.** Whether re-seating revives the old session role or requires a fresh invite, whether the org leftover (no seat cap) needs the same treatment, and whether owner transfer should be the only documented way to free the leftover — product calls. The route-only re-seat with a new UI token remains NEEDS-REVIEWER-RUN in the source evidence; no count was invented here.

---

## Row 10 — scoped quiet hours

**Question.** Should workspace/session quiet-hour rows apply at emit time, at delivery/digest time, or not at all?

**Today's behaviour.** A scoped quiet row is stored but inert: emit, `deliver_due` and `run_digests` read only the global row, pinned by `test_mp_quiet_hours_scoped.py::test_scoped_quiet_row_alone_is_ignored[nonurgent-workspace]` and `test_mp_quiet_hours_delivery_job.py::test_job_uses_only_the_global_row_for_quiet`.

**Options.**
1. Make `notify.emit` honour the most-specific enabled quiet row.
2. Make the delivery and digest jobs honour scoped rows too.
3. Keep scoped rows inert and document that they are preference records only.

### Option 1 — emit honours scoped row
(a) Diff (files touched: `section4/src/harness_orchestrator/notify.py`):
```diff
--- a/section4/src/harness_orchestrator/notify.py
+++ b/section4/src/harness_orchestrator/notify.py
@@
-        glob = next((r for r in rows if r["scope_kind"] == "global"), None)
+        glob = next((r for r in reversed(rows) if r["quiet_enabled"]), None) or next((r for r in rows if r["scope_kind"] == "global"), None)
```
(b) `opt-r10j1`: `test_mp_quiet_hours_scoped.py test_mp_quiet_hours_delivery_job.py test_notifications_delivery.py`. Last line: `6 failed, 38 passed in 2.43s`. Flips (MY DRAFTS): `test_mp_quiet_hours_scoped.py::test_scoped_quiet_row_alone_is_ignored[nonurgent-workspace|nonurgent-session|urgent-workspace|urgent-session]`, `::test_global_window_wins_over_a_different_scoped_window[global-inside]`, `test_mp_quiet_hours_delivery_job.py::test_job_uses_only_the_global_row_for_quiet`. No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/notify.py`.

### Option 2 — jobs honour scoped rows
(a) Diff (files touched: `section1/src/harness_identity/notifications.py`):
```diff
--- a/section1/src/harness_identity/notifications.py
+++ b/section1/src/harness_identity/notifications.py
@@
-            glob = next((x for x in prefs if x["scope_kind"] == "global"), None)
+            glob = next((x for x in reversed(prefs) if x["quiet_enabled"]), None) or next((x for x in prefs if x["scope_kind"] == "global"), None)
@@
-                     " AND scope_kind='global'"), {"t": team, "u": user})).mappings().first()
+                     " AND scope_kind IN ('global','workspace','session')"), {"t": team, "u": user})).mappings().all()
@@
-            gp = _load_prefs(g) if g is not None else {}
+            gp = _load_prefs(next((x for x in reversed(g) if x["quiet_enabled"]), g[0] if g else None)) if g else {}
```
(b) `opt-r10j2`, same command shape. Last line: `2 failed, 42 passed in 2.38s`. Flips (MY DRAFTS): `test_mp_quiet_hours_delivery_job.py::test_job_uses_only_the_global_row_for_quiet`, `::test_digests_ignore_a_different_scoped_quiet_row`. No repository-tree flip.
(c) Files touched: `section1/src/harness_identity/notifications.py`.

### Option 3 — documentation only
(a) Diff (files touched: `docs/notifications.md`):
```diff
--- a/docs/notifications.md
+++ b/docs/notifications.md
@@
-* **Quiet hours** (global row): `quietHours {enabled, start, end}` as `HH:MM` wall-clock in the person's
+* **Quiet hours** (global row): `quietHours {enabled, start, end}` as `HH:MM` wall-clock in the person's (workspace/session rows can be stored but are currently ignored by emit and by both delivery jobs)
```
(b) `opt-r10j3`, two drafts only. Last line: `22 passed in 1.43s`. Flips: none.
(c) Files touched: `docs/notifications.md`.

**What is NOT answered by the options.** Which row wins when several scoped rows conflict, whether urgent bypass still overrides a scoped window, and whether the UI should keep offering scoped quiet-hour fields — product calls.

---

## Row 11 — a missing staged copy: skipped / flagged / blocking

**Question.** When a manifest entry has no staged copy, should it be skipped, flagged, or block the staged-approvals route?

**Today's behaviour.** The staged-approvals route raises `FileNotFoundError` and the run is blocked; X1 shows a lost staged copy and a landed one are indistinguishable (no per-path hash), pinned by `test_mp_wedged_staging_route.py::test_wedge_route_matrix` and `test_mp_staged_copy_cases.py::test_no_per_path_hash_anywhere`.

**Options.**
1. Skipped — the W1 diff filters missing staged copies in `staging.py` only.
2. Flagged — the X1 alternative passes the workspace into `pending_groups` and skips only when target differs from baseline; touches `staging.py` AND `api.py`.
3. Blocking — keep the raise and document it.

### Option 1 — skipped (W1 diff)
(a) Diff (files touched: `section4/src/harness_orchestrator/staging.py` ONLY):
```diff
--- a/section4/src/harness_orchestrator/staging.py
+++ b/section4/src/harness_orchestrator/staging.py
@@
-        paths = sorted(p for p, m in manifest.items() if m["action"] == action)
+        paths = sorted(p for p, m in manifest.items() if m["action"] == action)
+        if action == "modify":
+            paths = [p for p in paths if (staged / "files" / p).is_symlink()
+                     or (staged / "files" / p).exists()]
```
(b) `opt-r11k1`: `test_mp_wedged_staging_route.py test_mp_staged_copy_cases.py test_staging_e2e.py`. Last line: `14 failed, 8 passed in 3.72s`. Flips (MY DRAFTS): `test_mp_wedged_staging_route.py::test_wedge_route_matrix`, `::test_what_clears_the_wedge[stage-again|restart-client|complete-again]`, `::test_other_points_wedge_the_same_way[unlink-4|unlink-5|unlink-6|mkdir-3|write_bytes-2|copy2-2]`, `test_mp_staged_copy_cases.py::test_missing_staged_copy_cases_are_pinned[A|B|C|D]`. No repository-tree flip.
(c) Files touched: `section4/src/harness_orchestrator/staging.py`.

CONTROL evidence (snapshot `control-r11`, `cp staging.py staging.py.mine`):
- exact old: `        paths = sorted(p for p, m in manifest.items() if m["action"] == action)`; exact new adds the three lines `        if action == "modify":`, `            paths = [p for p in paths if (staged / "files" / p).is_symlink()`, `                     or (staged / "files" / p).exists()]`.
- `grep -cF '        paths = sorted(p for p, m in manifest.items() if m["action"] == action)' staging.py` -> `1` before, `1` after revert; `grep -cF '                     or (staged / "files" / p).exists()]'` -> `0` before, `1` applied, `0` after revert. Each mutation uniqueness = 1.
- applied run: `FAILED section4/tests/unit/test_mp_wedged_staging_route.py::test_wedge_route_matrix` / `1 failed in 0.88s`.
- reverted with the edit tool; `cmp staging.py staging.py.mine && echo "cmp: IDENTICAL"` -> `cmp: IDENTICAL`.
- re-run: `1 passed in 0.55s`.

### Option 2 — flagged (X1 alternative)
(a) Diff (files touched: `section4/src/harness_orchestrator/staging.py` AND `section4/src/harness_orchestrator/api.py`):
```diff
--- a/section4/src/harness_orchestrator/staging.py
+++ b/section4/src/harness_orchestrator/staging.py
@@
     snap: dict[str, tuple[str, Any]] | None = None,
+    workspace: str | None = None,
 ) -> list[Group]:
@@
-        paths = sorted(p for p, m in manifest.items() if m["action"] == action)
+        paths = sorted(p for p, m in manifest.items() if m["action"] == action)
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
+            paths = [p for p in paths if landed(p)]
@@
-def pending_groups(run_id: str, root: str) -> list[Group]:
+def pending_groups(run_id: str, root: str, workspace: str | None = None) -> list[Group]:
@@
-    return _groups(baseline, staged, _load_manifest(staged))
+    return _groups(baseline, staged, _load_manifest(staged), workspace=workspace)
--- a/section4/src/harness_orchestrator/api.py
+++ b/section4/src/harness_orchestrator/api.py
@@
-    groups = await asyncio.to_thread(staging.pending_groups, runId, cfg[0])
+    groups = await asyncio.to_thread(staging.pending_groups, runId, cfg[0], cfg[1](runId))
```
(b) `opt-r11k2`, same command shape. Last line: `14 failed, 8 passed in 3.75s`. Flips: the SAME 14 MY DRAFTS as option 1; no extra flips, no repository-tree flip. Per X1, both diffs produce byte-identical outcomes: the "target differs from baseline" test cannot distinguish landed from lost because `stage()` restores target to baseline and `apply_group` advances baseline to the landed bytes.
(c) Files touched: `section4/src/harness_orchestrator/staging.py` and `section4/src/harness_orchestrator/api.py`.

### Option 3 — blocking, documentation only
(a) Diff (files touched: `docs/collaboration-contract.md`):
```diff
--- a/docs/collaboration-contract.md
+++ b/docs/collaboration-contract.md
@@
-summary/diff 422 `BAD_PROPOSAL`; paths are validated (422 `BAD_PATHS`: relative only, no `..`, no NUL, no backslash, at most 100 of at most 512 characters).
+summary/diff 422 `BAD_PROPOSAL`; paths are validated (422 `BAD_PATHS`: relative only, no `..`, no NUL, no backslash, at most 100 of at most 512 characters). A manifest entry whose staged copy is missing blocks the staged-approvals route rather than being silently skipped.
```
(b) `opt-r11k3`, two drafts only. Last line: `17 passed in 3.27s`. Flips: none.
(c) Files touched: `docs/collaboration-contract.md`.

**What is NOT answered by the options.** If skipped/flagged is chosen, who cleans the stale manifest and what "flagged" shows in the UI; how to make landed-vs-lost distinguishable (a per-path hash changes the manifest/approval schema, which neither diff does); and whether permanent blocking is acceptable when no human can reach the route — product calls.

---

## Run ledger

Each option run was focused: one or two `test_mp_*.py` drafts plus the touched module's repository test file, the section's own venv, snapshot-local PYTHONPATH, private basetemp, `-p no:cacheprovider`. Snapshots: `opt-<option-id>` under `/private/tmp/hy4-b20/y3/`. Exact command form:
```
cd <snap> && PYTHONPATH=<snap>/contracts/src:<snap>/section1/src:<snap>/section4/src \
  "<section venv>/bin/python" -m pytest <draft files> <repo test file> -q -p no:cacheprovider --basetemp=<snap>/bt
```
Counts and last lines are printed per option above; `opt-*/full_output.txt` holds the untruncated pytest output. Every applied mutation printed `COUNT ... 1` (uniqueness checked before edit). No assert-free tests were added and no test docstrings contain findings beyond one-line xfail reasons. Live-PG, browser, docker and real-UI cells carried in the source evidence remain NEEDS-REVIEWER-RUN; no count was fabricated for them.

## Final guard

`git -C "$REPO" status --porcelain | grep -E '/src/|section[0-9]+/tests/'` must be empty; the result is reported in the hand-off. No production file was edited in the MAIN checkout.
