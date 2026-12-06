---
type: task
title: 'Teaquetzl and Draj rumours follow the quest state'
description: 'Give the Teaquetzl (DSRUMTEA) and Draj fields (DSRUMDRJ) rumours that describe the world before the party acts quest-flag triggers and after-the-fact variants, as Gedron has.'
status: draft
task_state: proposed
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
