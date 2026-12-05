# Prompt: close capability-matrix row 56 (Accessibility, localization, clients) — 2026-11-30

Paste everything below the line into a fresh agent session opened on `/Users/user/untitled folder 2/harness`.

---

You are closing **row 56** of the Harness capability matrix (`docs/briefs/capability-matrix.md`). The matrix is at
55/61 verified. Your job is to move row 56 from `partial` to `verified` **honestly**, or to report exactly why it cannot be.
Nothing else in the matrix is in scope.

## The bar (owner ruling, 2026-11-29)

`verified` means **every directive of part 56 is implemented, or ruled out of scope by the owner**, with a directive map
and evidence. Row text alone is not the bar. Follow the format of `docs/briefs/evidence/s13-2026-11-29/README.md` and
its `partNN.md` files. Owner rulings already given:

- **Localization is OUT of scope** (English-only UI is accepted). Say so in the directive map with the ruling date.
- **A VoiceOver run is allowed** (macOS: `Cmd+F5` toggles it). You may drive it yourself; no third-party screen reader needed.
- Synthetic / demo-seeded data is fine. No real user data.

## What row 56 says is open (read the row first)

1. No screen reader pass.
2. Only `/login` and the run page were walked by the keyboard/reflow script (`section7/scripts/browser-check.mjs`,
   evidence `docs/briefs/evidence/s11/browser-check.md`).
3. No zoom / visual check.
4. English-only (now out of scope).

Already closed, do not redo: contrast and 24 px target size (2026-10-21, A7).

## Read first (in this order)

1. `docs/briefs/capability-matrix.md` row 56, and the part-56 text of the master prompt if referenced in
   `docs/briefs/evidence/s9/directive-map-and-verification-plan.md` — list every part-56 directive before testing anything.
2. `docs/accessibility.md`, `docs/runbooks/client-support.md`.
3. `section7/e2e/a11y.e2e.ts` — axe walk over every static route (F2). **Check whether it already ran green and where the
   evidence is**; if not, run it. It needs the stack from `section7/e2e/global-setup.ts`.
4. `section7/scripts/browser-check.mjs` and `docs/briefs/evidence/s11/browser-check.md` — the keyboard/reflow method.
5. `docs/briefs/PROJECT-STATE.md` §5 "Facts that bite" (macOS zsh, path with a space, root `.env` side effects).

## Work

The UI has 30 routes (`find section7/app -name page.tsx`). Cover all of them; dynamic routes via the demo-seeded run.

1. **axe on every route** at 320, 375, 768, 1280 px — 0 violations (WCAG 2.2 A/AA tags as in `a11y.e2e.ts`).
2. **Keyboard walk on every route**: extend `browser-check.mjs` (or the e2e suite — pick one, don't build both) so each
   route records: Tab stops, unnamed stops, visible focus change, no keyboard trap, skip link moves into `<main>`.
3. **Zoom / reflow**: 200% and 400% zoom (equivalently 640 px and 320 px CSS width at 1280 viewport) — no horizontal
   scroll except data tables, no clipped or overlapping text, no content lost (WCAG 1.4.4, 1.4.10). Screenshots for the
   worst three pages.
4. **VoiceOver pass** on the core flows: login → dashboard → open a run → send a direction → read the history log →
   settings/team. Record per step: what VoiceOver announced, whether landmarks/headings/live regions behave, and every
   defect. Write it as a table; screenshots of the VO caption panel where useful.
5. **Fix** every defect found, smallest diff, each with a unit or e2e assertion that **fails before the fix** (mutation
   check: revert the fix, show the test fails, restore).
6. Run `cd section7 && npm run typecheck && npx vitest run` and the a11y e2e suite; all green.

## Deliverables

- `docs/briefs/evidence/s14-2026-11-30/part56.md`: directive map (every directive → implemented / out of scope + proof),
  method, per-route result table, VoiceOver table, defects + fixes, mutation checks, raw output paths.
- Update row 56 in `docs/briefs/capability-matrix.md` and the counts line **only if every directive is closed**.
  Then 56/61 = 91.8%. Update `docs/briefs/PROJECT-STATE.md` §3/§4 item 4 and `docs/accessibility.md` to match.
- If any directive cannot be closed, leave the row `partial`, and say exactly which directive and why.

## Rules

- Do not touch other matrix rows. Do not claim readiness; the verdict stays NOT READY.
- Do not commit, push or deploy unless the owner asks. When asked: commit by explicit path only.
- No new dependencies (Playwright and `@axe-core/playwright` are already installed).
- Do not edit `.env` files or anything under `docs/briefs/hy4-*` (private hand-backs).
- Before claiming done, name the exact commands you ran and their results. No "should work".

## Hand-back format

One message: counts before/after, row 56 verdict, defects found/fixed (count + one line each), commands run with
pass/fail, files changed, anything left for the owner.
