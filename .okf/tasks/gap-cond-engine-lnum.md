---
type: task
title: 'DS1 translation gap: conditions on lnum values the engine computed (117 sites)'
description: 'Conditions on a local the DS engine fills itself (GET_ results, REQUEST returns) are skipped (80) or assumed true (37); find which commands set them and test them where GemRB has the same value.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: conditions on engine-computed lnum

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `condition: lnum[N] holds a value the engine computed`: 117 sites. `IF(N)` body skipped 57 (rgn02 D1RG0203.baf `GPL80@0x05b8`), `IF(N)` assumed true 34 (rgn03 G0700001 `70@0x0332`), `IFCOMPARE` body skipped 23 (rgn28 info point 1370 `GPL124@0x0934`).
- The translator does not know which statement filled the local; most are probably a few commands (a GET_ or REQUEST result written into lnum just before).

## Approach
1. For each site, find the assignment that feeds the local (same handler, earlier offset) and tally the commands.
2. Translate the top one or two as the IE trigger that reads the same value directly, instead of the variable.
3. A scenario for one site per translated command.

## Done when
The tally is in this task, the top command is translated (group before/after count in the result line), its scenario and `harness.py --all` pass.
