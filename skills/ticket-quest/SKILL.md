---
name: ticket-quest
description: Deliver a Jira ticket or feature in small verified units. Use for "work on this ticket", "implement PROJ-123", "build this", or any non-bug change.
---

# Ticket quest

You own the design: plan, delegate, review, verify.
Read `ground-rules` first.
Use `bug-hunt` instead for defects, `figure-it-out` for large or
multi-day work.

## Steps

1. **Intake.** Read the ticket with the Atlassian MCP (description,
   acceptance criteria, linked issues, comments, Figma links; open Figma
   with the Figma MCP when design matters). Restate the goal, the problem
   being solved, and the smallest change you expect. List acceptance criteria
   as a checklist; ask only about genuine product calls, not facts you can
   observe.
2. **Understand the area** with `how-tf`, and
   `who-did-this` if you plan to change existing behaviour.
   **Locate before you edit.** Write one line: "It lives in X.
   The change is Y." Check what earlier in the request path (routes, config,
   shared helpers) can already do it, and grep every caller of any shared
   helper you will touch. Edit a handler only if nothing earlier can.
3. **Name the data shape** and pick its structure (table, state machine,
   typed model). For a decision that is hard to reverse, get two competing
   designs from parallel subagents and choose; say why.
4. **Decompose** into small units, riskiest first, each ending in a check.
   Note which can run in parallel (disjoint files) and which share state.
5. **Build** each unit with the smallest change. Write the test with the
   behaviour (`ground-rules`: test behaviour, not implementation). Delegate
   self-contained units to `general-purpose` subagents with exact scope and
   success criteria; review their diffs.
6. **Verify** each unit, then the whole against the acceptance checklist on the
   real surface (run it, hit the endpoint, open the page).
7. **Review.** `what-could-go-wrong` on the change; `code-review` on the diff;
   `tear-it-apart` if the design was contested.
8. **Retro Q&A.** Use `ask_user` for 3-4 short questions: what was unclear in
   the ticket, which decision he would have made differently, what review
   found that the build should have caught, what to do next time. Log the
   answers with `skill-retro`. Skip only for trivial changes.
9. **Hand off.** Draft a short PR description (why first, then what, then how
   it was verified) and a Jira comment, and offer them. Do not post.

## Do not

We are seniors: simple, not over-engineered. If a feature is turning out more complicated than usual,
stop and say so. Don't introduce a new way of doing something the repo already
does: find how it does it (where values, config, state and data come from) and
follow that.

Use `pr-forge` for branch, commit and PR work (its Git conventions and the repo's CONTRIBUTING apply; the personal rule wins).

Commit, push, branch, open a PR, comment on or transition the ticket unless asked.
Don't add scope the ticket didn't ask for; note it as a follow-up.

**Reply:** goal, what you built, choices and why, acceptance checklist with
evidence for each item, open decisions. Tables for design alternatives.
