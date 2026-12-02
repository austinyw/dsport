---
type: task
title: 'Temples: healing and other cleric spells for money (BG2 temple screen)'
description: 'A temple screen where the party pays for healing, cure disease and other cleric spells.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/store-service-screens.md]
touches: [gemrb/GUIScripts/darksun/DSStore.py, tools/storeui.py, tools/translate/stores.py, tests/scenarios/temple_services.json]
tags: [shops, ui, spells]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-02T08:00:00Z
---

# Temples: healing and other cleric spells for money (BG2 temple screen)

## Goal
At a temple (or healer) the party buys healing, cure disease and other cleric spells, as in BG2 (`bg2temple.PNG`), in Dark Sun look.

## Context
- User instruction (2026-12-02) and the BG2 reference shots in `D:\Downloads\gemrb\dsport\ref\captures\` (main checkout, gitignored): [BG2-style shops](/ideas/bg2-style-shops.md). "These all should be used in the port, and should be useable like BG2 with the visual font of Dark Sun."
- The spells offered must be DS spells the port has as SPL; Dark Sun clerics are elemental, so pick the list from DS1's cleric spells, not BG2's.

## Approach
1. Survey DS1 for temples and healers (dialogs that heal for money today) and move them to a store with cures.
2. Temple screen in `DSStore` (spell list, price, description, the character it is cast on).
3. Scenario: buy a healing spell for a wounded PC, HP rise, gold drops.

## Done when
A DS1 temple or healer sells at least healing and one cure, scenarios pass.
