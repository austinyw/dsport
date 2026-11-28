---
type: task
title: 'Talk range for far field NPCs'
description: 'Serf DS66_10 in D1RG26 stands 312 px from walkable ground: the party talk range (200) cannot reach it, and a larger one would trip the 7-cell guard on vertical approaches.'
status: draft
task_state: open
priority: 2
size: M
depends_on: [/tasks/talk-unreachable-npc.md]
touches: [tools/translate/core.py, gemrb/GUIScripts/darksun/Game.py]
tags: [dialog, click, range]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-28T12:00:00Z
---

# Talk range for far field NPCs

## Goal
Clicking serf DS66_10 (D1RG26, 4512,3984) opens G0600001 like the other serfs.

## Context
- [Talk to NPCs the party cannot walk up to](/tasks/talk-unreachable-npc.md): the party's `IE_DIALOGRANGE` is 200 (`Game.SetTalkRange`), a click-talk starts within 40 + 200 px edge to edge. DS66_10's nearest walkable cell is 312 px away (horizontally).
- The limit is the translated guard: `core.range_formula` maps n DS cells to `Range(o, 3n)` search cells, and a search cell is 16x12 px while a DS cell is 48x48 px. So 7 cells = 336 px across but only 264 px down; a talk range above ~205 makes a vertical approach start the talk on "too far away".

## Approach
- Make talker-side RANGE guards direction-safe: e.g. use 4 search cells per DS cell (the vertical scale) for `LastTalkedToBy` / talker comparisons, so the guard is never stricter than DS in any direction; then raise TALK_RANGE to ~280. Check the scripts' sight guards (Range(Player1, ..)) are not changed by accident, and the `Range(LastTalkedToBy,9)` branches in G146000C.
- Or accept DS66_10 as unreachable by click (DS also needs the party within 7 cells; 312 px is 6.5 cells, so DS allows it).

## Done when
A scenario clicking DS66_10 from its nearest walkable point opens "Who are you?"; `talk_click_serf` and all scenarios pass.

## Depends on
- [Talk to NPCs the party cannot walk up to](/tasks/talk-unreachable-npc.md)
