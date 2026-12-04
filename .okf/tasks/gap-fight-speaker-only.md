---
type: task
title: 'DS1 translation gap: FIGHT turns only the speaker hostile (40 sites)'
description: 'DS FIGHT starts a combat at a cell (every creature of the group fights); the port maps it to Enemy() on the speaker only.'
status: draft
task_state: open
priority: 5
size: M
depends_on: []
touches: [tools/translate/actions.py, tests/scenarios]
tags: [translation, ds1, todo-gap, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T07:30:00Z
---

# DS1 gap: FIGHT on the speaker only

**Opened (agent, 2026-12-04):** from [todo-burndown-metric](/tasks/todo-burndown-metric.md). Counts at main adf7398.

## Context
- Group `FIGHT mapped to Enemy() on the speaker only (DS starts a combat at a cell)`: 40 sites, all `FIGHT()` (e.g. rgn03 G0690001 `72@0x1d60`).
- The statement is translated, so it plays, but a dialog that starts a fight with a group (guards, raiders) turns only the one creature hostile.
- Related: [instance-hunt-copies](/tasks/instance-hunt-copies.md) and [mind-all-copies](/tasks/mind-all-copies.md) for name-wide hostility.

## Approach
1. Find what DS treats as the combat's participants (the speaker's group or allegiance, creatures near the cell) from the GPL notes in the bundle.
2. Turn that set hostile (allegiance-wide `Enemy()`, or the group's members by name), keeping the speaker case as now.
3. A scenario: a dialog FIGHT with a group of three; all three become hostile.

## Done when
FIGHT turns the whole group hostile (group before/after count in the result line), the scenario and `harness.py --all` pass.
