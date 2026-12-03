---
type: task
title: 'Upstream PRs as two tasks: open work (with /code-review medium) + needs-user push'
description: 'Let unattended workers run /code-review medium, write the two-task shape into the upstream conventions, and reshape the parked upstream PR tasks into an open work task plus a short needs-user -submit task.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/workers.py, .okf/reference/gemrb-upstream-mrs.md, .okf/tasks/upstream-fullscreen-cursor.md, .okf/tasks/upstream-fullscreen-cursor-submit.md, .okf/tasks/upstream-fullscreen-window-size.md, .okf/tasks/upstream-fullscreen-window-size-submit.md, .okf/tasks/upstream-next-trigger-object.md, .okf/tasks/upstream-next-trigger-object-text.md, .okf/tasks/upstream-trigger-override-false-alarm.md, .okf/tasks/drmtxt2-upstream-mr.md, .okf/tasks/gemrb-crash-missing-animation.md]
tags: [gemrb, upstream, workflow, workers]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Upstream PRs as two tasks

## Goal
Each upstream PR is an open work task that Claude (Opus, interactive or a worker) takes all the way to a reviewed commit and issue/PR texts, plus a short `needs-user` task for the push and PR (user decision, 2026-12-02: "there should be a task that is open that claude can pick up to do the work but NOT review except at medium effort, and opus only. then there is a short task in which we push and set up an MR"; workers may run the review: option (a)).
Result: done. The shape is described in [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md) ("Who does what"), `workers.py` allows `/code-review medium`, and 7 parked tasks were reshaped.

## What changed
- `tools/workers.py`: `Skill(code-review)` is no longer disallowed (`DISALLOWED = 'Agent,Task'`). Prompt rule 6 allows only `/code-review medium <target>`, once per task, after a commit. Untested in a worker run so far: check the first upstream worker log, to confirm the review's fork runs without the blocked Agent tool and to see its cost against the $10 session cap.
- Reopened as work tasks (owed review, rebase, clang-format 17, lint, pr-text files): [upstream-fullscreen-cursor](/tasks/upstream-fullscreen-cursor.md), [upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md) (the user's choice (b)), [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md), [upstream-next-trigger-object-text](/tasks/upstream-next-trigger-object-text.md), [upstream-trigger-override-false-alarm](/tasks/upstream-trigger-override-false-alarm.md), [drmtxt2-upstream-mr](/tasks/drmtxt2-upstream-mr.md), [gemrb-crash-missing-animation](/tasks/gemrb-crash-missing-animation.md).
- `-submit` tasks (`needs-user`): the two fullscreen ones rewritten to push-only (the user's in-game checks stay there); five new ones filed.
