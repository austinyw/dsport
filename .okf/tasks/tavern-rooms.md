---
type: task
title: 'Taverns: rent rooms of different quality (BG2 rooms screen)'
description: 'Rent a room to rest at an inn: several room types with different bonuses and prices, the better ones only in nice places.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/store-service-screens.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, gemrb/override/restheal.2da, tools/plain/storesrc.py, tools/translate/stores.py, tests/scenarios/tavern_rooms.json, tests/scenarios/store_services.json, tests/scenarios/tavern_drinks.json, tests/scenarios/tavern_drinks_teaquetzl.json]
verify: [tavern_rooms, store_services, tavern_drinks, tavern_drinks_teaquetzl]
tags: [shops, ui, rest]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Taverns: rent rooms of different quality (BG2 rooms screen)

## Goal
An inn offers rooms as in BG2 (`bg2tavern.PNG`): pick a room type, pay, rest; better rooms give more, and "some rooms are only offered in nice places" (user).

**Result (2026-12-06):** Added BG2-style Rooms screen in `DSStore.py` (Peasant/Merchant/Noble/Royal rows left, description + Cost + Rent right, unavailable rooms disabled), `gemrb/override/restheal.2da` (+2/+5/+12/full HP), `rooms:` in `plain/storesrc.py`, and DS1 inns in `translate/stores.ROOMS` (Melkor/Gedron: Peasant/Merchant/Noble; Bowyer/Teaquetzl: Peasant/Merchant; Serf/Draj's fields: Peasant). Renting calls `GemRB.RestParty(18, -1, heal)` and advances the DS clock via `PartyRested`. Proved `tavern_rooms` (`--prove`), DS1 suite 137/137 passed; `todo_summary.py ds1` unchanged (1895 sites: 580 conditions, 391 skipped bodies).

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- Resting in the port: [rest-advances-ds-clock](/tasks/rest-advances-ds-clock.md). Check what a rented room does in GemRB 0.9.5 (healing per room type, time passed) before choosing the bonuses.

## Approach
1. Survey DS1 for inns and decide which places are "nice" (which room types each STO offers).
2. Rooms screen in `DSStore`; room prices per STO.
3. Scenario: rent a room, gold drops, the party rests and the clock advances.

## Done when
A DS1 inn rents rooms of at least two qualities with different effects, scenarios pass.
