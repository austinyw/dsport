---
type: task
title: 'Talk to NPCs the party cannot walk up to'
description: 'Clicking a serf in the D1RG26 fields never opens its talk: the PC walks to the edge of the crop rows and stops. DS talks from up to 7 cells away.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/Game.py, tests/scenarios/talk_click_serf.json]
tags: [dialog, click, pathing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T01:00:00Z
---

# Talk to NPCs the party cannot walk up to

## Goal
Found by [Talk range guards](/tasks/talk-range-guards.md) (2026-11-28): clicking a serf (object 66, e.g. DS66_4 at 1008,1728 or DS66_5) in D1RG26 never starts G0600001. The PC walks to the ledge above the crop row and stops; the harness reports "dialog did not start". The same dialog opens with the harness `talk` step (StartDialogNoSet from the serf), so the dialog is fine: GemRB cannot bring the talker into its talk distance.

**Result (2026-11-28):** the search map is right: the serfs stand on GMAP 0x40 (blocked, see-through) crop cells, 120-310 px inside, where DS forbids walking too. GemRB starts a click-talk once the PC is within 40 px + the talker's `IE_DIALOGRANGE` (default 15, edge to edge), and the Dialog action stays queued during the walk, so a larger range lets the talk start from the field's edge. `Game.SetTalkRange` (GUIScripts/darksun/Game.py) sets the party's `IE_DIALOGRANGE` to 200 on every EnterGame (v1 CREs do not store it). Scenario `talk_click_serf` (fails with the default range, passes with 200); DS66_5 (265 px) and DS66_2 (217 px, a vertical approach) open too. DS66_10 (312 px) stays out of reach: follow-up [Talk range for far field NPCs](/tasks/talk-range-far-serf.md).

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
