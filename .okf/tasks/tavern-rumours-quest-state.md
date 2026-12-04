---
type: task
title: 'Tavern rumours follow the quest state'
description: 'Give the Gedron rumours quest-flag triggers so the Wyrmias rumours stop (and after-the-fact ones start) once he is dead.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/tavern-rumours-review.md]
touches: [tools/translate/rumours.py, tests/scenarios/tavern_drinks.json]
tags: [shops, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T20:00:00Z
---

# Tavern rumours follow the quest state

## Goal
Rumours that describe Wyrmias in power (1, 2, 3, 11 in [Tavern drinks and rumours](/gameplay/tavern-drinks-rumours.md)) are only told while he lives; a few new ones tell of his fall afterwards.

## Context
- `GemRB.GetRumour` picks a random root state whose trigger is true, so a `Global("GF…","GLOBAL",n)` trigger in `rumours.RUMOURS` is all it takes.
- Find the flag Wyrmias' death sets (the Gedron dialogs, e.g. Linara's `@133`/`@191` branches in `work/ds1/src/dlg`). Melkor himself thanks the party for it (`@446`), so his dialog shows which flag.

## Done when
A scenario sets the flag and every drink then draws only the after-the-fact rumours (and the reverse without it).
