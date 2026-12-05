# Routes that close a removed member's leftover rows — 2026-11-29 (W2)

Snapshot `9fdf62b5` (section1 imports verified inside it). Draft
`test_mp_leftover_removal_routes.py` copied to the snapshot's section1/tests next to the
batch-17 V3 app draft. **7 passed twice** (1.33 s, 1.24 s) in the snapshot's **section1 venv**
with `PYTHONPATH=$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src:$SNAP/section8/src`,
private basetemp, `-p no:cacheprovider`. All asserted actions are real routes; raw SQL is used
only by the inherited fixtures, to seed agent rows and to read rows back. No production edit; no
ruling.

## Printed route lists (section1/harness_identity)
- **sessions.py** — 307 `POST /{sid}/runs`, 361 `DELETE /{sid}/runs/{run_id}`, 394 `POST /templates`, 505 `POST /{sid}/members`, 545 `PUT /{sid}/members/{ref}`, **574 `DELETE /{sid}/members/{ref}`**, 626 `POST ""`, 742 `PATCH /{sid}`, 787 `POST /{sid}/apply-template`, 912 `POST /{sid}/pause`, 918 `POST /{sid}/complete`, 924 `POST /{sid}/archive`, 930 `POST /{sid}/restore`, 936 `POST /{sid}/delete`, 944 `POST /{sid}/purge`, **987 `POST /{sid}/owner`**.
- **workspaces.py** — 346/382/411 (templates, allowlist POST, allowlist DELETE), 428 `POST ""`, 547 `PATCH`, 595 `PUT settings`, 624 revert, 641 apply-template, 683 `PUT /{ws_id}/members/{user_id}`, **723 `DELETE /{ws_id}/members/{user_id}`**, 756/783 projects, 825/852 bindings, 905/911/917/923 pause/archive/restore/delete.
- **orgs.py** — 336 `POST /invites/accept`, 461 `DELETE /me/identity`, 516 `POST ""`, 584 `PATCH`, 690 execution-control, 730 `DELETE /{org_id}`, **875 `DELETE /{org_id}/members/{user_id}`**, 926 invites, 1026 invite DELETE, 1059 teams POST, **1089 `DELETE /{org_id}/teams/{team_id}/members/{user_id}`**, 1174/1257 service identities.
- **teams_api.py** — **131 `DELETE /teams/{team_id}/members/{user_id}`**, 193 `PATCH /teams/{team_id}/members/{user_id}`.

The previous batch-17 V3 draft's `test_grep_for_a_route_that_closes_a_leftover` asserted only
`lines is not None`; it has been **deleted** from `test_mp_leftover_caps_real_app.py` (the V3
draft is now 3 tests (the deleted test had 4 parametrized cases)). Every claim below is backed by a route probe with asserts.

## Table: scope x action x actor x answer x row afterwards
| Scope | Action (real route) | Actor | Answer | Row afterwards |
|-|-|-|-|-|
| session | `DELETE /sessions/{sid}/members/{eng}` after team removal | manager (boss) | **204** | single row `status=removed`, `left_at` set, role `participant`; active 2→1 (99→98 with 97 seeded agents) |
| session | roster after that DELETE | boss | 200 | eng still listed with `accessLost: true` |
| session | audit after that DELETE | — | one `session.member_removed` row | detail `before.role=participant`, `after.status=removed`, `leaderCleared=false` (leader is a collab-side field; this app never sets it) |
| session | same DELETE a second time | manager | **204 idempotent** | row unchanged; no second audit row |
| session | DELETE of a leftover **owner** | manager | **409 `OWNER_CANNOT_LEAVE`** | row stays `owner/removed` |
| session | DELETE of a leftover owner | self (fresh bearer) | **409 `OWNER_CANNOT_LEAVE`** | unchanged |
| session | `POST /sessions/{sid}/owner` to hand the leftover owner back to an active member | manager | **200** | owner moves; row remains `removed` |
| session | DELETE after that transfer | manager | **204** | row `removed`, seat freed |
| workspace | `DELETE /workspaces/{wid}/members/{eng}` | boss (workspace owner) | **204** | no `workspace_members` row for eng |
| workspace | DELETE the last owner | boss | **409 `LAST_OWNER`** | nothing changes |
| org | `DELETE /orgs/{org}/members/{eng}` | boss (org owner) | **204** | no active `org_members` row for eng |
| org | DELETE the only org owner | boss | **409 `LAST_OWNER`** | nothing changes |
| cap | leave the leftover, close it, add two others | boss | 99→98→99→100 active | next add 201; re-adding the removed user at 100 → **409 `MEMBER_LIMIT_REACHED`**, row stays `removed` |
| session re-seat | close leftover, then team re-seat and `POST /sessions/{sid}/members` | boss | **201 changed=true** | the **same row** is reactivated: one row, `active`, `left_at=NULL` |

**Caveats.** (a) The owner case is probed on a second team that is **not** linked to an org, so
`require_team_stepup` is a no-op. On the org-linked V3 team the same `POST /{sid}/owner` route
hit `sqlite3.OperationalError: no such table: policy_documents` (the scratch app does not create
the 0038 step-up tables), so that variant is **NEEDS-REVIEWER-RUN**. (b) The team re-seat before the
final re-add uses the V3 fixture-level `fresh_headers` (reverse soft removal + mint a bearer);
a route-only re-seat with a real login remains **NEEDS-REVIEWER-RUN**. (c) The `leaderCleared=false`
value is a property of this app's fixtures, not a claim about the collab leader table.

Open question only: should team removal itself close these rows? No ruling here.

## Negative controls (all in the snapshot copy, restored byte-identically)
| # | file | old → new (exact) | `grep -cF` | FAILED line | claim protected |
|-|-|-|-|-|-|
| 1 | sessions.py | `        new = "left" if selfie else "removed"` → `        new = "active"  # MUTATION-W2-1` | 1 | `5 failed, 2 passed` | the session DELETE actually frees the seat (this one makes it stop freeing) |
| 2 | sessions.py | `            raise _err(409, "OWNER_CANNOT_LEAVE", "the session owner cannot leave or be removed")` → `            pass  # MUTATION-W2-2` | 1 | `1 failed, 6 passed` | owner leftover cannot be closed by DELETE |
| 3 | workspaces.py | 4-line DELETE+commit+audit block → `        pass  # MUTATION-W2-3` + the last two lines | 1 | `1 failed, 6 passed` | workspace DELETE closes the leftover |
| 4 | orgs.py | 6-line `UPDATE org_members SET removed_at` block → `        pass  # MUTATION-W2-4` | 1 | `1 failed, 6 passed` | org DELETE closes the leftover |
| 5 | sessions.py | `    if (cur is None or cur["status"] != "active") and active >= MAX_MEMBERS:` → `    if False:  # MUTATION-W2-5` | 1 | `1 failed, 6 passed` | the 100-seat cap refuses the re-add |
Control 1 is the behavioural control that changes the exact behaviour the task pins (the DELETE
freeing the seat). All five restores printed `IDENTICAL` via `cmp`.
