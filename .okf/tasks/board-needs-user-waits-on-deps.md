---
type: task
title: 'Board: a needs-user task whose dependencies are not done shows as blocked'
description: 'upstream-trigger-override-false-alarm-submit sat under "Needs the user" although its work task (no branch, no drafts yet) is still open. okf_tasks.bucket now puts a needs-user task with unfinished depends_on under Blocked.'
status: draft
task_state: done
priority: 3
size: XS
depends_on: []
touches: [tools/okf_tasks.py]
tags: [workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T18:00:00Z
---

# Board: a needs-user task waits on its dependencies

## Goal
The "Needs the user" list holds only what the user can act on now.

## Context
- The two-task PR shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)) files `upstream-<x>-submit` as `needs-user` with `depends_on` the work task. The work task may file it before it has run, as [upstream-trigger-override-false-alarm-submit](/tasks/upstream-trigger-override-false-alarm-submit.md) was: the user saw it in their list with no `pr-trigger-override-flags` branch and no drafts.
- `okf_tasks.bucket` returned `needs-user` before looking at `depends_on`.

## Change
`bucket`: a `needs-user` task with a `depends_on` that is neither `done` nor `needs-user` goes to "Blocked"; it moves to "Needs the user" when they are. A task waiting only on other `needs-user` tasks (a stacked PR's `-submit`, e.g. upstream-bcs-truncated-eof-submit) stays in the user's list: the user does both in order. Also moved: upstream-all-pcs-dead-crash-submit (its work task is claimed and still open). `ready()` and the task states themselves are unchanged (workers never claim `needs-user`).

## Done when
The board lists upstream-trigger-override-false-alarm-submit under Blocked, not Needs the user. Done 2026-12-04.
