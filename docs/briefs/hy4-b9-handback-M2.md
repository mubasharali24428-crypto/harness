# hy4 batch 9 hand-back — M2 (approval digest and replay adversarial tests)

## Assumptions

Same pinned snapshot and run recipe as M1 (`0c5a064b`; import path under `/private/tmp/hy4-b9/snap`). The collab SQLite fixture (`test_collab_backend.env`) is used with `HARNESS_PILOT_TEAMS` and `HARNESS_ALLOW_SELF_APPROVAL` deleted by an autouse fixture. Two claims are run sequentially because the SQLite fixture cannot interleave transactions; the file says so at the claim test. No production edit in the main checkout.

Plan: 1. read the seven approval functions -> verify: file:line notes. 2. draft six areas -> verify: draft passes. 3. five negative-control mutations -> verify: each fails and cmp restores. 4. second run -> verify: unchanged counts.

## Status / duration

DONE (with two DEFECT? xfails, not fixed). 2026-11-28 21:26–21:31 PKT (~00:05).

## Files written

- `docs/briefs/evidence/mp/test_mp_approval_adversarial.py` (draft; copied into snapshot `section4/tests/unit/` to run)

## Test counts as pytest printed

First passing run: `15 passed, 2 xfailed, 319 warnings in 1.92s`.
Post-restore re-run: `15 passed, 2 xfailed, 319 warnings in 2.32s`.
Combined second run of all four drafts: `54 passed, 5 xfailed, 483 warnings in 2.79s`.

Invariants and negative controls (one sentence each):
- a. amend voids the old digest for both claim and apply — control: remove `d` from `proposal_digest` parts (fails the digest-change assertion); separately, stop amend resetting state (fails `state == pending`).
- b. two claims of one approved row yield exactly one 200 and one coded 409 — control: no single mutation reversed the CAS winner on its own; the amend-state mutation breaks the related digest-void chain. Sequential method stated in the test.
- c. a repeated decision never flips state twice, from the same or a different actor — control: removing leadership from the CAS plus `_require_leader` no-op lets the old leader re-decide (`409 == 403` failure).
- d. unsafe path shapes are refused 422 — control: allow `..` in `validate_paths` (`201 == 422`).
- e. a decision is accepted only while `expires_at` is strictly future — control: drop `expires_at > :ts` from the decision CAS (two `200 == 409` failures).
- f. the current leader decides and a demoted leader is refused — control: `_require_leader` no-op (`409 == 403`).

DEFECT? findings, strict xfail, not fixed:
- `collab.py:115-130` `validate_paths` accepts a symlink-style segment (`src/link/file`) and duplicate/case-variant path lists; `collab.py:95-102` sorts paths so the digest treats them as distinct.

## Negative-control evidence

All mutations applied with the edit tool to snapshot `collab.py`; backup `collab.py.mine` made with `cp` first; all restores reverted with the edit tool and proved with `cmp`.

1. Digest mutation (`parts = {"a": action, "p": sorted(paths)}`): `FAILED ...test_amend_after_approval_voids_old_digest_for_claim` with `AssertionError: assert ('pending' == 'pending' … '53347cce…' != '53347cce…')`; cmp `M2 NC-A cmp: IDENTICAL`.
2. `validate_paths` `..` allowed: `FAILED ...test_validate_paths_currently_rejects_the_documented_shapes[dotdot]` with `assert (201 == 422)`; cmp `M2 NC-B cmp: IDENTICAL`.
3. Amend keeps state approved: `FAILED ...test_amend_after_approval_voids_old_digest_for_claim` with `assert ('approved' == 'pending')`; cmp `M2 NC-C cmp: IDENTICAL`.
4. Decision CAS without expiry: `FAILED ...test_decision_expiry_boundary_with_frozen_clock[ttl_minus_1]` and `[ttl_exact]`, each `assert (200 == 409)`; cmp `M2 NC-D cmp: IDENTICAL`.
5. `_require_leader` no-op: `FAILED ...test_leader_change_between_request_and_decision` with `assert (409 == 403)`; cmp `M2 NC-E cmp: IDENTICAL`.

Discarded attempt: removing `digest = :g` from the claim CAS left both target tests passing (the surrounding state checks still refused), so it was reverted; `cmp` identical before the next control.

## Least sure of

Whether the two `validate_paths` xfails should be classified as a defect in validation or as an accepted design limitation of a path-prefix check that does not resolve symlinks.
