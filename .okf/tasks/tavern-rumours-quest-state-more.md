---
type: task
title: 'Teaquetzl and Draj rumours follow the quest state'
description: 'Give the Teaquetzl (DSRUMTEA) and Draj fields (DSRUMDRJ) rumours that describe the world before the party acts quest-flag triggers and after-the-fact variants, as Gedron has.'
status: draft
task_state: done
verify: [tavern_drinks_teaquetzl, tavern_drinks]
parent: tavern-rumours-quest-state
priority: 7
size: S
depends_on: [/tasks/tavern-rumours-quest-state.md]
touches: [tools/translate/rumours.py, tests/scenarios/tavern_drinks_teaquetzl.json]
tags: [shops, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T12:00:00Z
---

# Teaquetzl and Draj rumours follow the quest state

## Goal
Like Melkor's Wyrmias rumours ([Tavern drinks and rumours](/gameplay/tavern-drinks-rumours.md), `rumours.WYRMIAS_RULES`/`WYRMIAS_GONE`), the rumours of the other two keepers that state the situation before the party acts are told only while it holds, and a few after-the-fact ones follow.

## Context
- Candidates: Teaquetzl 7 (the army massing) and 8 (no word from Gedron: false once Wyrmias is gone, so `WYRMIAS_RULES` is enough there); Draj 2 (the campaign), 6 (Tectuktitlay gone), 7/8 (Dagolar alive).
- Find each flag the way Gedron's were found: the line in which an NPC reacts to the outcome (a "thank you" or "is dead" state) and the trigger of that root state, then who sets it. `GN0xx` bit flags (`BitCheck`) as well as `GFnnn` globals.

## Done when
A scenario sets each flag and draws only the matching rumours (and the reverse without it).

## Outcome (2026-12-10)
Result: Teaquetzl 7 (army massing) and Draj 2 (campaign) are told only while GF631 (the Drajian army turned back, G1760001, journal WAR2) is clear, Teaquetzl 8 (no word from Gedron) only under `WYRMIAS_RULES`, Draj 7/8 (Dagolar) only while `SPRITE_IS_DEADDS26` is 0; after-the-fact variants: Teaquetzl two for GF631 and one for `WYRMIAS_GONE`, Draj one for GF631 and two for Dagolar's death. Draj 6 (Tectuktitlay withdrawn) stays `True()`: he stays withdrawn through all of DS1 (`@2623`).
- Dagolar sets no DS flag when he dies (grep of `work/ds1/src` for DS26/Dagolar: only locals and the device's `DestroySelf`), so the port's death var is the marker; the device kill sets none: [dagolar-device-death-var](/tasks/dagolar-device-death-var.md).
- `tavern_drinks_teaquetzl` sets each flag alone, all three, and none, drawing both DLGs 400 times each: run log `flags () : DSRUMTEA 11 DSRUMDRJ 11`, `('GF631',) : 12 11`, `('GN052',) : 11 11`, `('SPRITE_IS_DEADDS26',) : 11 11`, all three `12 11`, PASS.
