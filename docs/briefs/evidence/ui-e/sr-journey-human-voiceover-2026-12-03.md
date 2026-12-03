# Human screen-reader script — VoiceOver / NVDA (owner-arranged)

Use the **RC stack** (`http://localhost:3011`) after an approved rebuild, or the local guard build with real keyboard only. Each step: note what the reader **announces**, not only what is on screen.

## Setup

1. Enable VoiceOver (macOS) or NVDA (Windows).
2. Sign in as a team admin (not guest).
3. Set viewport to **375×812** for phone steps.

## Journey A — Shell and skip link

1. Load `/`. Tab once — confirm **Skip to content** is first.
2. Activate skip — focus lands in **main** (`#main-content`).
3. Open navigation via the top-bar control — drawer opens; **Close navigation** when open.
4. Dismiss drawer via scrim click.

## Journey B — Run workspace (phone)

1. Open a demo or replay run at 375px.
2. Open **Diff** — bottom **sheet** opens; title matches the pane; **Close** dismisses.
3. Tab to **composer** — reachable without horizontal scroll.
4. Enable **Reduce motion** in OS settings; reopen Diff — sheet appears without long animation.

## Journey C — Phone triage

1. Open `/triage`.
2. Heading **Needs you** is announced.
3. If items exist, **Approve** and **Deny** are the only action buttons per row.

## Journey D — Settings sample

1. `/settings/account` — every field has a visible label; errors are announced when shown.
2. `/settings/team` — table fits width; **Role** column is reachable without sideways scroll.

## Record

- Save findings to `docs/briefs/evidence/ui-e/sr-journey-human-<date>.md`.
- Compare with `sr-journey-routes-<date>.md` from `e8.guard.ts`.