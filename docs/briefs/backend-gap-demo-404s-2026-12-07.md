# Backend gap: demo-run 404s (T3)

Date: 2026-12-07. Lane: UI enhanced layer (`ui-e1-g1`). Status: **OPEN, backend/seed**.
No product code changed: both 404s are missing backend data, not UI route/URL bugs.

Evidence base: E0 report 2026-11-21 ("New backend gaps" #1–2: `/projects/:p/tree` and
the plan-pane fetch) plus the code paths below. Not re-run against RC: the RC rebuild
is owner-gated (T0c). Where a live run was impossible, this note names the endpoint and
the only 404 branch instead of claiming a reproduction.

## 1. `/projects/:p/tree` 404

- UI call: `GET {SANDBOX_BASE}/api/v1/sandbox/{projectId}/tree?path=`
  (`section7/app/projects/[projectId]/tree/treeApi.ts`). The URL matches the backend route.
- Backend: `section5/src/harness_sandbox/tree_api.py` → `get_project_tree`.
- Why it 404s: the route lists the workspace of an **active sandbox task** for the project.
  The demo seeds create no sandbox task or workspace:
  - `deploy/seed_demo.py` creates a project and a repo label only;
  - `POST /api/v1/orchestrator/demo/seed` (`section4/src/harness_orchestrator/demo.py`)
    writes project, run, plan, PR, cost and event rows from recorded material — no
    workspace and no task.
  After the demo run finishes there is no active task either, so the route answers
  `404 {"error": {"code": "PATH_NOT_FOUND", "message": "no active sandbox task for project '…'"}}`.
- Fix options (backend/owner decision): seed a demo workspace + sandbox task; serve the
  tree from the recorded demo diff files; or hide the tree entry for demo/repo-less
  projects behind an honest empty state.

## 2. Plan-pane 404

- UI call at E0 time: `GET {ORCHESTRATOR_BASE}/api/v1/orchestrator/runs/{runId}/plan`
  (`getPlan` in `section7/src/lib/api.ts`, used by the E0 plan pane in `WorkingArea`;
  today `sharedRunPanel.tsx` fetches the goal the same way). The client maps 404 → null,
  so the pane renders without plan data instead of crashing. The URL matches the backend route.
- Backend: `section4/src/harness_orchestrator/api.py` → `get_plan`, which answers
  `404 PLAN_NOT_FOUND` when `service.get_plan` raises `KeyError` (no `plan_id` on the
  rehydrated run, or the plan id is absent from the in-memory planner registry).
- Why it 404s: the demo run's plan is persisted in `agent_plans`, but this read path
  depends on in-memory run/planner state. A 2026-12-07 probe on the demo-seed test harness
  showed a freshly seeded run answers 200 both before and after a service restart, so
  current seeds rehydrate fine; the E0 RC demo run was answered 404 by this endpoint.
  The exact RC state could not be re-inspected without the RC stack.
- Fix options: durable fallback in `service.get_plan` reading `agent_plans` (the same
  legacy source `plans._sync_legacy` already mirrors for plan versions); or an explicit
  "No plan recorded" state in the pane instead of a silent null.
