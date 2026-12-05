---
type: task
title: 'SaveGame args: push the branch, open the GemRB issue and PR'
description: 'User pushes pr-upstream-savegame-args to austinyw/gemrb and opens the issue, then the PR, from the drafts in pr-text; a short session checks them and records the links.'
status: draft
task_state: proposed
parent: upstream-savegame-args
priority: 8
size: XS
depends_on: [/tasks/upstream-savegame-args-fix.md]
touches: [.okf/reference/gemrb-reference.md, .okf/tasks/upstream-savegame-args-fix-submit.md]
tags: [gemrb, upstream, saves, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# SaveGame args: push the branch, open the GemRB issue and PR

Second half of the two-task shape ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md), "Who does what"): [upstream-savegame-args-fix](/tasks/upstream-savegame-args-fix.md) prepares the commit and texts. Same steps as [upstream-savegame-preview-null-submit](/tasks/upstream-savegame-preview-null-submit.md): Claude checks for duplicates, the user pushes and opens the issue and PR, a short session records both links in [GemRB reference](/reference/gemrb-reference.md) and runs `tools/upstream_check.py sonar <PR>`.

## Done when
Both links are recorded in GemRB reference.
