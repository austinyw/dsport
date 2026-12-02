---
type: task
title: 'Taverns: rent rooms of different quality (BG2 rooms screen)'
description: 'Rent a room to rest at an inn: several room types with different bonuses and prices, the better ones only in nice places.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/store-service-screens.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, tools/storeui.py, tools/translate/stores.py, tests/scenarios/tavern_rooms.json]
tags: [shops, ui, rest]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Taverns: rent rooms of different quality (BG2 rooms screen)

## Goal
An inn offers rooms as in BG2 (`bg2tavern.PNG`): pick a room type, pay, rest; better rooms give more, and "some rooms are only offered in nice places" (user).

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- Resting in the port: [rest-advances-ds-clock](/tasks/rest-advances-ds-clock.md). Check what a rented room does in GemRB 0.9.5 (healing per room type, time passed) before choosing the bonuses.

## Approach
1. Survey DS1 for inns and decide which places are "nice" (which room types each STO offers).
2. Rooms screen in `DSStore`; room prices per STO.
3. Scenario: rent a room, gold drops, the party rests and the clock advances.

## Done when
A DS1 inn rents rooms of at least two qualities with different effects, scenarios pass.
