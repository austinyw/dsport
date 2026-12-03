---
type: task
title: 'Push and open the PR: Upstream: HaveSpellRES is false while no spell is marked'
description: 'The user pushes pr-havespellres-marked and opens the issue and PR prepared by upstream-havespellres-marked; a short session records the links.'
status: draft
task_state: in-progress
priority: 6
size: XS
depends_on: [/tasks/upstream-havespellres-marked.md]
touches: [.okf/reference/gemrb-reference.md]
tags: [gemrb, upstream, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T18:00:00Z
---

# Push and open the PR: Upstream: HaveSpellRES is false while no spell is marked

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-havespellres-marked](/tasks/upstream-havespellres-marked.md) prepares the commit and texts.

## Goal
The PR for `pr-havespellres-marked` is open on github.com/gemrb/gemrb, with its issue, and both links are recorded.

## Steps
1. Push `pr-havespellres-marked` (one commit) to `origin` (austinyw/gemrb); open the issue from `D:\Downloads\gemrb\pr-text\issue-havespellres-marked.md`, then the PR from `pr-havespellres-marked.md` with `Fixes #<issue>`.
2. A short session checks both against the drafts and the pushed commit, records the links in [GemRB reference](/reference/gemrb-reference.md) and sets this task `done`.
3. Once the fix is in the GemRB the port ships, DSCOMBAT's `ForceMarkedSpell(1)` workaround can go: file that as its own task then.

## Result (2026-12-03)
Issue https://github.com/gemrb/gemrb/issues/2601 and PR https://github.com/gemrb/gemrb/pull/2602 opened by the user. Both bodies match the drafts (`Fixes #2601`); the PR head is `798691ec0`, the same as the local commit and the fork's branch. SonarCloud passed; Actions and AppVeyor were still running. Links recorded in [GemRB reference](/reference/gemrb-reference.md). Workaround removal filed as [havespellres-workaround-drop](/tasks/havespellres-workaround-drop.md) (`later` until a shipped GemRB has the fix).
