# RC closure — 2026-12-03

Branch `ui-e1-g1` @ `a51c926d` plus follow-up slices (landmarks, cost `byRun`, pane layout, RC smoke).

## RC image

| Tag | Image | Port |
|-----|-------|------|
| `ui-e1-dec03b` | `harness-frontend:vui-e1-dec03b` | `http://localhost:3011` |

```bash
cd deploy && HARNESS_IMAGE_TAG=ui-e1-dec03b docker compose -p harness-rc \
  --env-file "/Users/user/untitled folder 2/harness/.env" \
  -f docker-compose.yml -f docker-compose.rc.yml build frontend && \
  docker compose -p harness-rc --env-file "/Users/user/untitled folder 2/harness/.env" \
  -f docker-compose.yml -f docker-compose.rc.yml up -d --no-deps --no-build frontend
```

Backends remain `harness-backend:vv90hy4t2` — **`byRun` on live `/models/spend` needs a models image that includes ledger + OpenAPI** (UI uses fixture/mocks in guards).

## Verification (2026-12-03 evening)

| Check | Result |
|-------|--------|
| `npm run typecheck` | pass |
| vitest | **1486** passed |
| `test_ledger.py` | **22** passed (`byRun` wire + `SpendSummaryResponse`) |
| e8 + e9 guards (local `:3201`) | **16/16** |
| perf-check (`node scripts/perf-check.mjs`) | landing-phone CLS **0.036**; run-diff-phone CLS **~1.02** (E8 sheet modal — documented exception) |
| Docker build `ui-e1-dec03b` | success |
| `visual.e2e.ts` on `:3011` | **1 passed** (~1.3m; 9 console lines, no new failures) |
| `rc-closure.guard.ts` on `:3011` | **2/2** |

### RC Playwright

```bash
cd section7
E2E_BASE_URL=http://localhost:3011 E2E_API_URL=http://localhost:18001 \
  E2E_IDENTITY_CONTAINER=harness-rc-identity-1 npx playwright test e2e/visual.e2e.ts

G2_BASE_URL=http://localhost:3011 E2E_BASE_URL=http://localhost:3011 \
  npx playwright test -c playwright.guard.config.ts e2e/rc-closure.guard.ts --trace off
```

Visual run may log console CORS noise for `ws-ticket` (`:3011` → `:18001`); does not fail the spec when thresholds pass.

## Shipped in this closure slice

- **Landmarks:** `PublicPageChrome` on `/login`, `/pricing`, `/docs`; e8 guard public-pages case.
- **Cost byRun:** `ledger.spend_summary` + cost dashboard table; e9 guard `cost-by-run`; API `SpendByRun` model.
- **Mobile pane:** bottom `Sheet` + desktop `aside` (CSS split); centre no longer `display:none` on phone.
- **RC smoke:** `e2e/rc-closure.guard.ts` (demo → diff sheet @375, public `#main-content`).

## Explicitly deferred

| Item | Note |
|------|------|
| Remind API | UI copy only; no orchestrator route |
| Hunk-level review comments | unchanged |
| Live WebSocket presence | poll-based `PresenceAvatars` |
| `multiplayer.e2e.ts` | pilot stack `:3107`, real services |
| `globals.css` deletion pass | budget pinned; ~2100 lines |
| Phone CLS ≤ 0.05 with `?pane=diff` | modal sheet shift; track in E8 follow-up |

## Artifacts

- Perf: `docs/briefs/evidence/ui-e/e0-perf-2026-11-21.{json,md}`
- Visual baselines: `docs/briefs/evidence/ui-e/baseline/*.png` (refreshed after RC visual run when executed)
- SR inventory: `docs/briefs/evidence/ui-e/sr-journey-routes-2026-12-03.md`