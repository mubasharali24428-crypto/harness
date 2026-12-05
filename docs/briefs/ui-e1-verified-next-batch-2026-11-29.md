# E1 verified, and the next batch (2026-11-29)

Pin: branch `claude/beautiful-galileo-zh09xv`, tip `bb861611` (8 commits on `0c5a064b` = origin/master, 0 behind).
Same rules as `ui-enhanced-layer-opus-prompt-2026-11-29.md`: commit by path, no push, no RC rebuild or paid run without a yes.

## What I re-ran, and what came out

| Claim in the hand-back | Result | How |
|---|---|---|
| tip, 8 commits, only `section7` + evidence docs | holds | `git archive`, `git diff --stat 0c5a064b` |
| no new dependency | holds | `package.json` and lockfile diff is empty |
| clean `npm ci`, typecheck 0, 134 files / 1,448 tests, build passes | holds | fresh snapshot of the tip |
| start of phase 130 files / 1,336 tests | holds | same steps on `0c5a064b` |
| `/dev/ui` listed in build, 404 in production | holds | `next start`: `/dev/ui` 404, `/login` 200 |
| `/dev/ui` browser suite 11/11 on a normal Mac | holds | bundled Chromium, no `PW_CHROMIUM_PATH` |
| 75 contrast pairs | holds | `themeContrast.test.ts` |
| CSS 1,956 → 1,791, `tokens.css` 244, total 2,035 | holds | line counts at both commits |
| metrics table (CLS 0.1712 → 0.0454, LCP 228 → 268, sideways 77/117 px → 0, 44 screens) | holds | `metrics-before-after.json` |
| light theme stays light on `/settings/account`; old code flipped to dark | **holds in a real browser** | old build: `data-theme=dark`, 1 hydration error; new build: `light`, 0 |
| Team and Keys don't jump at phone width | **holds, not zero** | own fixtures, 400 ms API delay: Keys@375 0.1712 → 0.0011; Team@375 0.127 → 0.020; Team@1440 0.100 → 0.025 (all under 0.05) |
| T4 not on the branch | holds | `app/login/page.tsx` has no 409 handling |

Three negative controls fail on the right test and restore byte-identical: remove `notFound()` from `/dev/ui` (devUiRoute), make the account card token-gated again (hydrationSafety), add `.grid{}` to `globals.css` (tokensSource).

## Defects found (none blocks E1; all feed the tasks below)

1. **T4 as written cannot work on a default deployment.** Proven with a throwaway section1 test (scratchpad, not committed): with `require_ownership=True` (the default), a user in two teams who passes `/auth/verify-otp` gets **409 "Select an existing team to sign in"** and the code is already consumed (replay → 401 `INVALID_CODE`). `VerifyOtpRequest` has no `teamId` (`app.py:467-470`), `verify_otp` ends in `login_or_register(session, email)` (`auth.py:300`), and the legacy `/auth/login` that does accept `teamId` answers 403 `OWNERSHIP_REQUIRED`. So the owner's T4 ("409 then a Team ID field, retry with `{email, teamId}`") only works where ownership is off. Also the 409 body names no teams, so the user would have to know a Team ID.
2. **Team members table at 375 px hides the Role column.** The page no longer scrolls sideways, but the overflow moved into the table's own scroller (`Table.tsx` `overflowX: auto`) with no cue; the screenshot shows Name, Email, "huma…" and nothing after. Role is the main thing the Team page exists to show.
3. **The fixes have no durable guard.** The account light-theme fix is pinned only by "the card is in the server HTML". CLS, the hydration sweep (26 routes × 2 themes), axe and the sideways-scroll check were scratch scripts and are not on the branch, so nobody can re-run the before/after numbers.
4. **Small report errors.** The report says "7 local commits, not pushed" (it is pushed, 8 commits). It says the flat primary button touches "about 30 files"; `variant="primary"` appears in 25 non-test files.

## Owner decisions that gate work

- **D1 (T0a).** Approve the E1 screenshots, or list changes.
- **D2 (T4, new).** Multi-team email login needs a backend change in section1 auth, not a UI-only change. Smallest version: `verify-otp` accepts an optional `teamId`; on 409 it does not consume the code and returns `{teams:[{id,name}]}`. Then the UI shows a team picker. Say yes to a section1 change, or drop T4 and keep SSO as the multi-team path.
- **D3 (T0c).** RC rebuild yes or no.

## Tasks for the UI session (run in this order; one per session unless noted)

**G1. Tables at phone width.** For every `<Table>` use (Team, Keys, Billing, Notifications, Governance), at 375 px make the column that identifies the row's state visible without sideways scroll: stack the row, or keep the first two columns and fold the rest into a second line, or at minimum show a scroll cue and make the Role column second. Done when: a Playwright check at 375 asserts the Team role text is inside the viewport (or a cue element exists), a unit test pins the chosen layout, axe stays clean, and the four screenshots for Team are refreshed. Control: revert the layout change, the check must fail.

**G2. Committed UI guard suite (no RC needed).** Add `playwright.guard.config.ts` and specs `e2e/*.guard.ts` that run against `next build && next start` with route-mocked APIs (answer CORS preflight, 400 ms delay; model them on the fixtures in `e1-report` and keep them in one file). Cases: zero hydration errors on all 26 static routes in dark and light; stored `harness.theme=light` stays `data-theme="light"` on `/settings/account`; CLS ≤ 0.05 on every settings route at 375 and 1440; no horizontal page scroll at 375; axe clean. Done when: the suite passes on the tip **and fails on `f22a108` for exactly these three cases**: account light flip, Keys@375 CLS, governance/notifications sideways scroll. Run it on both and paste the two result tables. Document the command in the report. This is separate from T5 (RC visual baseline).

**G3. Report corrections.** Fix the two statements in defect 4 in `e1-report-2026-11-29.md` (count the files with a command and put the command in the report). One commit, report only.

**T2. Copy sweep** (owner's list, unchanged; can run beside G1/G2): remove "(creates in S6)" on Meeting; plain wording for the onboarding readiness enums; relative times with `<time>` and a tooltip on `/portal`; unit tests on the strings.

**After D1:** T5 (re-baseline `e2e/visual.e2e.ts`), then E2 per the owner's list.
**After D2:** T4 rewritten as the picker described above, with the section1 test first (multi-team user, OTP kept on 409, picker retry succeeds), then the UI, then `e2e/ui-op-login-team-live.e2e.ts`.
**After D3:** T1, T3.

## Rules for the hand-back

- Every claim comes with the command that produced it and the number it printed.
- Every new test gets a control: change the behaviour it claims to pin, show it fail, show the file restored (`cmp`).
- List any test you wrote without an `assert`.
- Do not mark a browser claim done from a unit test; say which one you ran.

## Replacement line for T0b in the owner's list

T0b Verify E1: DONE 2026-11-29 from a fresh `npm ci` of tip `bb861611`, including the browser claims (light theme on `/settings/account`, CLS on Team and Keys, `/dev/ui` 404 in production, 11/11 browser suite). See this file.
