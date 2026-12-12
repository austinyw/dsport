---
type: task
title: 'The record screen lists a dual''s new class first (Preserver/Gladiator 1/3)'
description: 'DS1 capture 016 shows Cermak as "Preserver/Gladiator 1/3" (new class first); DSRecord.Classes lists the classes.2da row order, so the port shows "Gladiator 3 / Preserver 1".'
status: draft
task_state: done
parent: ds1-dual-from-gladiator
priority: 8
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSRecord.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, ui, fidelity]
verify: [ds1_default_party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Dual-class name order on the record screen

**Opened (agent, 2026-12-10):** follow-up of [ds1-dual-from-gladiator](/tasks/ds1-dual-from-gladiator.md). Capture 016 (ref/captures/ds1-gog-2026-12-04) names Cermak "Preserver/Gladiator 1/3": DS1 lists a dual's new class first. `DSRecord.Classes` follows the FIGHTER_MAGE row (IE_LEVEL, IE_LEVEL2), so it reads "Gladiator 3 / Preserver 1". Justification: one-line fidelity fix on a screen the player reads; the old class is known from IE_MC_FLAGS (MC_WAS_*), so list it last for a dual. Check how DS1 orders a multi-class too (captures 009-016) before changing it.

## Done when
A dual's record screen lists the new class first, as capture 016; `ds1_default_party` checks it.

## Result
**Result (agent, 2026-12-12):** `DSRecord.Classes` moves the member whose classes.2da `MC_WAS_ID` matches `IE_MC_FLAGS & MC_WAS_ANY_CLASS` to the end, so Cermak reads "Preserver 1 / Gladiator 3" as capture 016; `ds1_default_party` now asserts `[('Preserver', 1), ('Gladiator', 3)]` (PASS 14/14, 2026-12-12). Multi-class order checked in captures 014/015: K'Ratchek "Fighter/Druid/Psionic" matches the row order, Cilla "Preserver/Druid/Thief" does not (port: DRUID_MAGE_THIEF); left unchanged, filed as proposed [ds1-multi-class-name-order](/tasks/ds1-multi-class-name-order.md) since two samples do not fix DS1's rule.
