---
type: task
title: 'DS1: the player character disappears after walking through the opening gate'
description: 'In DS1, after walking through the gate at the start, the players character disappeared.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/build_game.py, tools/translate/, tests/scenarios]
tags: [ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T05:00:00Z
---

# DS1: the player character disappears after walking through the opening gate

**User report (2026-12-19):** "after walking through the opening gate my character disappeared".

## Do
- Find the gate (the first exit or door the party passes in the opening area; the slave pens / arena start) and what runs on passing it: a region change, a TELEPORT, a CREATE/REMOVE of objects, a culled or deactivated actor. Use the `gemrb-live` MCP: load DS1 at the start, walk the party through, check the party list, each PC's area, position and visibility (`Deactivate`, invisible state, stuck off the walkable map) after it.
- Ask which character "my character" is only if the evidence does not show it: start with the protagonist and all four party members.

## Done when
- The cause is named; a scenario walks the party through the gate and checks every party member is in the new area, active, visible and selectable; passes.
