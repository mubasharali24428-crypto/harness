# Executing approvals after a crash — 2026-11-28 (R6)

Snapshot `0c5a064b`. Draft `test_mp_executing_recovery.py` (13 passed twice). The row reaches
`executing` through real calls only (request → decide → claim), then the frozen clock advances
2 hours (past the 3600 s approval TTL). **Pins current behaviour; no ruling.**

Code paths that read or write `executing` (all printed before citing): `collab.py:1186` claim CAS
writes it, `:1200` audit, `:1217` complete CAS reads it, `:1226` complete audit, `:1324` and
`:1518` list/blocking queries include it, `api.py:1393` apply calls claim first,
`retention.py:39,91` treats it as open so retention skips the run. `expire_stale_approvals`
(`collab.py:1348-1350`) and `_invalidate` (`collab.py:829-834`) touch only pending/approved.
No startup sweep was found that moves an abandoned `executing` row.

| Actor | Action | Answer | Evidence |
|-|-|-|-|
| requester (eng2) | claim again | 409 NOT_APPROVED | `collab.py:1184-1197` |
| current leader (lead) | claim again | 409 NOT_APPROVED | same |
| third participant (boss, not joined) | claim again | 403 NOT_LEADER | `collab.py:1170-1173` |
| requester / leader / third | decide | 403 NOT_LEADER (non-leader) or 409 NOT_PENDING (leader) | `collab.py:1112,1131-1155` |
| requester | amend | 409 NOT_AMENDABLE | `collab.py:1064-1081` |
| leader / third | amend | 403 NOT_REQUESTER | `collab.py:1060-1062` |
| requester | complete ok=true | 200 → completed | `collab.py:1214-1229` |
| requester | complete ok=false | 200 → failed | `:1210,1214-1229` |
| current leader | complete | 200 (leader is an executor) | `collab.py:1170-1173` |
| new leader (after handoff) | complete | 200 → completed | same; handoff `collab.py:755-813` |
| third participant (not executor) | complete | 403 NOT_LEADER | `collab.py:1170-1173` |
| any viewer | GET /approvals | row still listed as executing and still counts as open | `collab.py:1010-1043,1324,1518` |

Open question for a person (question only): is a recovery path intended for a row left executing
when the process dies between claim and complete?
