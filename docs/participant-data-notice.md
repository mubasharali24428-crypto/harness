# What this pilot records about you (participant notice)

Give this page to every pilot participant before their first task. It is written for them, not for engineers; the
detailed table is `docs/data-map.md`.

## What we record, and why

| What | Example | Why | Who can see it |
|---|---|---|---|
| Your account | email, display name, team, role | to sign you in and decide what you may do | your team admins; your organization's admins |
| What you ask and say | run goals, guidance, comments, approvals and their reasons | the product needs them to run and review work | everyone on the team that owns the run |
| What the agent did | plan, steps, tool calls (not hidden reasoning), changed files, results | so you and your team can review and undo it | everyone on the team that owns the run |
| Who was there | presence (active, idle, away; bucketed, not exact), who held control | so collaborators know who is acting | the people in that run; you can limit your presence in settings |
| Usage numbers | how many runs, tokens and cost per run and team; approval wait times; interventions | to keep spending inside limits and to measure the pilot | billing managers (cost); the pilot operator (`pilot_metrics`, counts and ids only) |
| Request logs | time, route, result and a request id, with your user id anonymised | to find and fix errors you report | operators |
| Security events | sign-ins, refused actions, admin changes (audit trail) | to protect the team and prove what happened | team admins; organization administrators |

## What we do not record

No browser analytics or tracking scripts, no keystroke or screen recording, no ad or profiling data. Nothing is sold or
sent to an analytics company.

## Where your data can go

Only to services your organization has chosen: the AI model provider (your prompts and the code context a run needs),
the email provider (sign-in codes and notifications you opted into), GitHub if your team connects it, and webhooks or
security sinks your team admins add. The list with countries is `docs/legal/SUBPROCESSORS.md`.

## How long we keep it

Handled notifications are deleted after 90 days. Where the operator runs the retention service (ask; it is optional),
expired sign-in codes and sessions are removed a day after they expire, the event stream after 30 days and audit
records after 365 days. Data under a retention hold (for
example during an investigation) is kept until the hold is released, including in backups. You can erase your account
at `/settings/account`: your name and email are removed and your past actions keep only an anonymous id.

## Questions

Ask the pilot operator named in your pilot agreement. Telling us something is wrong is part of the pilot; it is
recorded as feedback (`docs/runbooks/pilot.md` section 4).
