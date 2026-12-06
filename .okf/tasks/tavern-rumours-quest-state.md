---
type: task
title: 'Tavern rumours follow the quest state'
description: 'Give the Gedron rumours quest-flag triggers so the Wyrmias rumours stop (and after-the-fact ones start) once he is dead.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/tavern-rumours-review.md]
touches: [tools/translate/rumours.py, tests/scenarios/tavern_drinks.json]
tags: [shops, content]
verify: [tavern_drinks]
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

## Outcome (2026-12-06)
- There is no single death flag: Wyrmias' rule ends with any of `GN052` bits 16 (bargain), 64 (beaten) or 128 (left the region). Melkor's thanks (`@448`) test bit 16 and Linara's (`@109`) test 64|128; `@446` (the context's guess) is a goodbye line and `GF277` is a spell-book reward. Details in [Tavern drinks and rumours](/gameplay/tavern-drinks-rumours.md).
- `rumours.py`: rumours 1, 2, 3 and 11 get `WYRMIAS_RULES`; four new ones (12-15) get `WYRMIAS_GONE`.
- `tavern_drinks`: 300 `GetRumour` draws for each of `GN052` = 0, 16, 64, 128 and 0 again, plus one real Drink press after the bargain.
- Result: Wyrmias rumours stop and four after-the-fact ones start once `GN052` has bit 16, 64 or 128; suites on 5e5fce2a: DS1 136/136, DS2 21/21 (-j2, 4 flaky under load, passed on rerun).
- Follow-up: [tavern-rumours-quest-state-more](/tasks/tavern-rumours-quest-state-more.md) (Teaquetzl and Draj).
