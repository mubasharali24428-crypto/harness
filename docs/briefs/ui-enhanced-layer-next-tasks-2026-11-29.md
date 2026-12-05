# UI enhanced layer: next tasks after E1 (2026-11-29)

Same rules as `ui-enhanced-layer-opus-prompt-2026-11-29.md` (hand-written stack per amended D-U1, 11/13/15/20 type scale, commit by path, no push, no RC rebuild or paid run without a yes). One task per session unless noted.

## Before E2 (owner-gated, do first)

- **T0a Review E1 screenshots.** Owner looks at `docs/briefs/evidence/ui-e/e1/`, especially the flat primary button (about 30 files) and the settings tab bar. Reply approve or list changes.
- **T0b Verify E1 (DONE 2026-11-29 from a fresh `npm ci` of origin tip `bb861611`: typecheck clean, 134 files / 1,448 tests, build passes, `/dev/ui` 404 in prod, no package.json change; browser claims still open).** The E1 work sits on branch `claude/beautiful-galileo-zh09xv` (tip `bb86161`), which is not in the local harness worktrees. Merge or cherry-pick it locally with the owner's go-ahead, then run: `cd section7 && npm run typecheck && npm test && npm run build`, and expect 134 files / 1,448 tests. Spot-check `/dev/ui` (dev build) and `/settings/team` in a browser. Do not trust the report's numbers until this passes.
- **T0c RC rebuild decision.** Needed to re-run `e2e/visual.e2e.ts` and `scripts/perf-check.mjs` against real data (E1 compared local builds with fixtures only; INP unmeasured; `/dashboard/cost` and `/onboarding` unchecked on real data). Owner says yes or no.

## E2 Shell, navigation and speed (next phase)

Spec: master prompt §7 E2. Concretely:
1. Sidebar grouped Needs you / Working / Done with counts; project switcher always shows the current project; j/k + Enter; unread dot from event timestamps; client search over loaded runs with the "searched N loaded runs" empty state.
2. Fix the sidebar-footer layout shift when the run list fills in (E1 logged it for E2).
3. `/runs` shows plain status labels, never `pr_opened` and friends (E0 audit #1). Fix run-id headings on Evidence and Checkpoints (audit #2) if cheap, else E3.
4. Palette: recent items, fuzzy ranking, shortcut hint per item. Prefetch run data on hover/focus. Collapsible sidebar (⌘B), resizable right pane with remembered width.
5. Exit: INP ≤ 200 ms on sidebar and palette, CLS ≤ 0.05 on `/runs`, real-window recording dark and light of navigating 10 runs, axe clean, report `e2-report-<date>.md`.

## Parallel-safe small tasks (can run beside E2, different files)

- **T1 Cost page honesty (E9 slice, small).** `/dashboard/cost`: money format (two decimals from one cent, "< $0.01" below, "unknown" never `$0`); label or hide the model named `stub`; per-run and per-model breakdown only when data exists. Needs real data: use RC only after T0c.
- **T2 Copy sweep.** Remove "(creates in S6)" on Meeting; plain wording for the onboarding readiness raw enums such as `ENGINE_L…`; relative times with `<time>` tooltip on `/portal`. Unit tests on the strings.
- **T3 Demo-project 404s.** Diagnose, do not fake: `/projects/:p/tree` and the plan-pane fetch 404 on the RC demo run. Write a backend-gap note naming the endpoint and the seed; fix only if it is a UI route/URL bug.
- **T4 Login team picker (F2).** If not already on the branch: 409 then a Team ID field, retry with `{email, teamId}`; add `e2e/ui-op-login-team-live.e2e.ts`. UI only, no new endpoint.
- **T5 Visual-regression guard.** Re-baseline `e2e/visual.e2e.ts` after E1 is approved so E2 onward diffs against the new look; document how to refresh it.

## Later phases, in order

E3 live run transcript (step blocks, j/k, denials as blocks, plain-words headings) → E4 composer power (slash menu, `@path`, searchable model picker, drafts) → E5 review/diff (kills the dead-end `/review`; X-07 three approval renderings and X-21 severity grid land here, policy-engine mapping only) → E6 first five minutes (fix `/onboarding` failing request) → E7 non-gated multiplayer/portal polish → E8 phone, reduced motion, sr-journey on every route → E9 the rest of the house and final `globals.css` trim.

Still gated, do not build: presence beyond today's, multiplayer build (P-D7), P-17 portal role, risk tiers (D-U4), the since-last-iteration data source (backend decision).
