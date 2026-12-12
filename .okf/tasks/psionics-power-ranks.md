---
type: task
title: 'Psionics: power ranks in the power check'
description: 'DS1''s power check adds the member''s rank in the power (rank − 1; 1 when learned, +1 per extra learning from an item or level-up study, at most 30, saved as PSPP); the port counts every rank as 1.'
status: draft
task_state: in-progress
parent: psionics-power-check-maintenance
priority: 6
size: M
depends_on: [/tasks/psionics-power-check-maintenance.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/GUIScripts/darksun/DSLevelUp.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py]
tags: [psionics, rules]
verify: [psionics_power_ranks, psionics_power_check, psionics_psp_pool, levelup_party1, levelup_party2, levelup_party3, levelup_party6, levelup_cleric_ranger, ds2_levelup_party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T21:30:00Z
---

# Psionics: power ranks in the power check

**Opened (agent, 2026-12-10):** follow-up of [psionics-power-check-maintenance](/tasks/psionics-power-check-maintenance.md).

## Why
[DS1 psionics](/gameplay/psionics.md) "Using a power" step 2: score = ability + modifier + rank − 1. `DSPsionics.Score` leaves out the rank (every rank 1), so a psionicist who studied a power again at level-up, or learned it again from an item, fails its check more often than in DS1. DS1's default party and DS2's roster may carry ranks above 1 (`PSPP`).

## Do
- Find where the port could keep a rank per (PC, power) (a saved field, like the pool in `IE_XPVALUE`), and how DS1's pregens' / DS2's roster ranks read (`extract`, `pregens.ds2_roster`).
- Add the rank to `Score`; raise it where DS1 does (level-up pick of a known power, items `RDFF` 1400-1499), or file those as their own tasks. The level-up picks exist since levelup-training-powers-spells: `DSLevelUp.PowerItems` fixes a known power's row at 1; a rank raise would let it go above.

## Done when
A scenario sees a rank-3 power's score two above a rank-1 one's.
