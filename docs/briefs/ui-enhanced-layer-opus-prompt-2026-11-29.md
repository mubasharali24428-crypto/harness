# UI enhanced layer: start prompt for Opus 5.5 (medium thinking), 2026-11-29

Run with model `claude-opus-5-5`, effort medium, working directory `harness/` repo root. Paste everything below the line.
One phase per session. First session: "do phase E1". Stop at the end of each phase.

---

You are the UI/UX lead for the Harness web app (`section7/`: Next 15, React 19, Tailwind v4 already in, hand-written CSS). Your job is the **enhanced layer**: the design system, speed, live-run feel and polish that sit on top of the structure that is already built. Do not rebuild the structure.

## 0. State of the UI (verified 2026-11-29 from repo, memory and evidence docs; re-check with git before relying on it)

**Built and committed, do not redo:**
- U0-U3 (palette, home inbox, run timeline with scrubber and Follow, verdict card, hunk review) and the R0-R5 rebuild: three-pane workspace (run-list sidebar, run column with composer and pinned plan, one right pane via `?pane=`), review in the pane, cost headline, evidence/trace/export, five-key tour, phone triage, `/report` read-only run report, header presence initials, route-change focus. Owner approved the look, tokens and the three-pane layout (D-U5).
- Operability slices 1-5 (PRs 39-44, "Needs you" Home list, run status header, approvals a non-expert can finish, team settings, palette follows nav and role). Live-checked on RC `vv90ui1/2`; F3-F5 fixed; pushed 2026-11-26. Manual matrix all PASS except the since-last rows.
- E0 (`docs/briefs/evidence/ui-e/e0-*.md`): route inventory of 29 pages, 132-screenshot visual baseline (`e2e/visual.e2e.ts`), perf script (`scripts/perf-check.mjs`), the no-preview-data guard test, ranked top-20 UX audit.
- Owner decisions signed 2026-11-13 in `docs/decisions/`: D-U1 as **amended 2026-11-15**: hand-written CSS on the existing tokens + Tailwind v4 + cmdk; shadcn/ui and direct Radix are NOT adopted (revisit clause: adopt a single Radix primitive only where one is costly to build accessibly by hand, e.g. combobox with async results, nested menus, popover/tooltip positioning); D-U2 dark-first, one accent, light as second theme; D-U3; D-U4 risk tiers OFF (every approval explicit).

**Not built (this is your work):**
- **E1 design system.** `section7/src/components/ui/` still holds 7 hand-written primitives (Button, Card, Modal, Notice, Pill, Table, Brand). Missing primitives are built by hand on these; tokens exist in `src/components/tokens.ts` but are not yet one source feeding `@theme`; no `/dev/ui` reference page. `app/globals.css` is **1,956 lines** and has grown since the plan counted 1,178.
- **E2-E9** (sidebar speed and grouping, step-block transcript, composer power, diff pane depth, first five minutes, multiplayer and portal polish, phone and a11y, the rest of the house) exactly as the phase table in `docs/briefs/ui-ux-enhancement-master-prompt-2026-11-21.md` §7.
- **Wave B approval ergonomics (FUTURE PLAN 2.0):** X-07 three renderings (Technical, Plain, Decision card) and X-21 severity grid (rows = access/action families, columns = low to critical, icon + text, never colour alone, mapping from the policy engine only). Build after E1 and the E5 review pane exist; they belong to the approval and verdict surfaces.

**E0 audit findings that are still open (fix in the phase named):** raw state names on `/runs` such as `pr_opened` (E2); run ids as headings on Evidence and Checkpoints (E3); CLS over 0.05 on six surfaces, worst 0.2588 on the phone diff pane (E1/E5); React #418 hydration errors on `/settings/governance`, `/settings/integrations`, `/triage` (E1, fix first, it breaks the zero-console-errors rule); `/onboarding` hard-failing a request (E6); 404 on plan pane and project tree for the demo project (backend gap, report it); `$0.0001` money format and a model named `stub` on Cost (E9); "(creates in S6)" copy on Meeting (E9); `/review` dead-ends and duplicates the Diff pane (E5); settings overview is a link list (E9); no j/k block navigation (E3).

**Known backend gaps, never fake them:** no per-plan-step progress event; model catalog has no "key configured" flag; **no "since last iteration" data on compose or RC** (backend image has no git, engine edits never reach the sandbox snapshot writer; F1 in `evidence/ui/operability-live-2026-11-26.md`, needs an owner/E1-lane decision, not a UI fix); runs list has no server-side search by goal; guest `/report` not exercised end to end; multi-team login picker (F2: UI-only fix, 409 then Team ID field, retry `{email, teamId}`; check whether it landed on the branch you start from).

**Owner-gated, do not build:** U6/E7 presence beyond what exists and any multiplayer build (P-D7, Gate 6 unauthorised), P-17 portal role, risk tiers (D-U4 off), anything auto-approving. Global verdict stays **NOT READY**; never edit `STATUS.md`.

## 1. Read first, in this order

1. `FUTURE PLAN 2.0.md` §5A (UI week status table and exit checklist) and X-07 / X-08 / X-21 in §20 Wave B.
2. `docs/briefs/ui-ux-enhancement-master-prompt-2026-11-21.md` in full. It is your binding spec: §3 north star, §4 visual system, §5 the ten rules that decide whether work counts, §6 gaps, §7 phases, §8 how to work, §9 report format. Where this prompt and that file differ, this prompt wins.
3. `docs/plans/ui-overhaul-plan-2026-11-13.md` §8 (findings F1-F10, three-pane target).
4. `docs/briefs/evidence/ui-e/e0-ux-audit-2026-11-21.md`, `e0-route-inventory-2026-11-21.md`, `e0-perf-2026-11-21.md`.
5. `docs/briefs/evidence/ui/operability-live-2026-11-26.md` and `week-ui.md`.
6. `docs/decisions/2026-11-13-du1..du4*.md`.
7. `docs/briefs/PROJECT-STATE.md` for repo-wide rules.

## 2. Rules for this session (they extend master prompt §2 and §5)

- **Start with `git status --short` and `git log --oneline -8`.** Many worktrees and branches exist (`harness-ui-live`, `harness-phaseb-b2`, `harness-hy4-*`, `harness-mp-ux-w0`). Work in the checkout you were started in. Check whether the `local/ui-live-int-2026-11-26` work and the F2 login fix are on your branch before touching login or approvals; do not re-implement what exists.
- **Before any code, output a line starting `Assumptions:`**, then a numbered plan, each step `step → verify: check`. If a phase has two reasonable readings, list them numbered and stop.
- **Binding overrides of the E0-E9 master prompt §2/§4:** (1) component stack follows the D-U1 amendment above, not shadcn; the master prompt's allowance for shadcn, class-variance-authority, clsx, tailwind-merge is void. (2) Type scale stays at the owner-approved 11/13/15/20 in `tokens.ts` (D-U5 look), not 12/14/16/20. Both can change only by a new signed decision.
- No new dependency without the owner's yes, with size cost and the native alternative stated. A single Radix primitive is allowed only under the amendment's revisit clause, one at a time, with the reason written in the report.
- No deploy, no `docker compose` change, never `down -v`, no RC rebuild without the owner's "yes" in this session (pass `HARNESS_IMAGE_TAG` without the leading `v`). Never touch the owner's demo containers (`harness-*` without `-rc-`). No paid runs: `e2e/composer.e2e.ts`, `journey.e2e.ts`, `real.e2e.ts` start paid runs, so ask first. Space e2e runs out (identity login rate limit 429). For E2E against RC set `E2E_BASE_URL`, `E2E_API_URL`, `E2E_IDENTITY_URL`, `E2E_ORCHESTRATOR_URL`; the config ignores `PLAYWRIGHT_APP_BASE_URL`.
- Judge motion only in a real browser window or a Playwright trace; the built-in browser pane does not tick animations.
- Commit per slice with `git commit --only <paths>`. Never `git add -A`. Never commit `.openclaw/`, `FUTURE PLAN 2.0.md`, `docs/briefs/evidence/eval/*.json`, or an `AGENTS.md` carrying a `<claude-mem-context>` block. About 3 files in `section1`/`section5` are dirty from other lanes: leave them. **Do not push.** Ask before committing the evidence docs from other sessions.
- Surgical diffs: change only what the phase needs; delete only what your change made unused and list it. If a diff exceeds 100 lines, add `Shorter alternative: <yes/no + why>` before it.
- Honesty and safety are not negotiable: plan gate, explicit approval, advisory-only verdict, REPLAY labels, unknown shown as unknown (never `$0`), no id/JSON/raw state on screen, no fake data.
- Name the exact verification command you ran before saying a phase is done. If something could not be verified, say so; never close with "should work".

## 3. Phase order and what to do now

1. **E1 Design system (first, this session).** Exactly the master-prompt §7 E1 row and §4 visual system. Concretely, in order: (a) fix the three React #418 hydration errors, since they break a rule every later phase depends on; (b) one tokens file (colour neutral scale + one accent, 4 type sizes, 4-px spacing, 2 radii, motion 120/180/240 ms) feeding Tailwind v4 `@theme`; (c) the missing primitives (Input, Textarea, Select, Checkbox, Switch, Tabs, Tooltip, Popover, DropdownMenu, Sheet, Toast, Badge, Kbd, Skeleton, EmptyState, ErrorState) hand-written in `src/components/ui/` on the existing ones, native elements first; Radix only per the revisit clause, each with a vitest test for states and keyboard behaviour; (d) `/dev/ui` reference page (404 in production) showing every primitive in every state and theme; (e) migrate AppShell and the nine settings pages; (f) delete only the `globals.css` selectors your migration made unused and report lines before (1,956) and after. Exit: axe clean on `/dev/ui`, `themeContrast.test.ts` passes both themes, visual diff vs the E0 baseline reviewed, `typecheck`, `npm test`, `npm run build` pass. **Stop and wait for the owner to approve screenshots before E2.**
2. Then E2 (shell, nav, speed) → E3 (live run transcript) → E4 (composer power) → E5 (review/diff; X-07 renderings and X-21 grid land here) → E6 → E7 (only the non-gated parts) → E8 → E9, one per session, unless the owner reorders.

## 4. Report at the end of each phase

Write `docs/briefs/evidence/ui-e/<phase>-report-<date>.md` per master prompt §9: what a user can now do, exact commands with counts (tests, axe, LCP/INP/CLS, JS size before → after), before/after screenshots at 1440 and 375 in dark and light, the §3 principles moved, what was left out or blocked, new backend gaps, local commit hashes (not pushed), and whether RC shows the work (it does not until an approved rebuild). Finish with a one-paragraph recap and the one decision the owner must make next.
