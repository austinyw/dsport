---
type: task
title: 'Talk to NPCs the party cannot walk up to'
description: 'Clicking a serf in the D1RG26 fields never opens its talk: the PC walks to the edge of the crop rows and stops. DS talks from up to 7 cells away.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/rgn2area.py]
tags: [dialog, click, pathing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T01:00:00Z
---

# Talk to NPCs the party cannot walk up to

## Goal
Found by [Talk range guards](/tasks/talk-range-guards.md) (2026-11-28): clicking a serf (object 66, e.g. DS66_4 at 1008,1728 or DS66_5) in D1RG26 never starts G0600001. The PC walks to the ledge above the crop row and stops; the harness reports "dialog did not start". The same dialog opens with the harness `talk` step (StartDialogNoSet from the serf), so the dialog is fine: GemRB cannot bring the talker into its talk distance.

## Context
- DS lets the party talk from a distance: the serf's handler only refuses at more than 7 cells (GPL 60@0x000e, "You are too far away to talk to the serf.").
- GemRB's click-to-talk walks the PC next to the target first (Dialog action, MoveNearerTo); an unreachable target ends the walk with no talk.
- Check the search map around the serfs (crop rows impassable? the serf placed on blocked cells?) in rgn2area, and whether other field NPCs share it.

## Approach
- Find why the serf's cell is unreachable (search map vs DS passability).
- If the serf stands where DS also forbids walking, look for a native way to talk from range (a larger talk distance, or placing the CRE on the nearest passable cell).

## Done when
A scenario clicking DS66_4 (like `talk_range_guard`, which uses `talk`) opens "Who are you?"; all scenarios pass.

## Depends on
- Nothing.
