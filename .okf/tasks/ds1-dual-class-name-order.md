---
type: task
title: 'The record screen lists a dual''s new class first (Preserver/Gladiator 1/3)'
description: 'DS1 capture 016 shows Cermak as "Preserver/Gladiator 1/3" (new class first); DSRecord.Classes lists the classes.2da row order, so the port shows "Gladiator 3 / Preserver 1".'
status: draft
task_state: in-progress
parent: ds1-dual-from-gladiator
priority: 8
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSRecord.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, ui, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Dual-class name order on the record screen

**Opened (agent, 2026-12-10):** follow-up of [ds1-dual-from-gladiator](/tasks/ds1-dual-from-gladiator.md). Capture 016 (ref/captures/ds1-gog-2026-12-04) names Cermak "Preserver/Gladiator 1/3": DS1 lists a dual's new class first. `DSRecord.Classes` follows the FIGHTER_MAGE row (IE_LEVEL, IE_LEVEL2), so it reads "Gladiator 3 / Preserver 1". Justification: one-line fidelity fix on a screen the player reads; the old class is known from IE_MC_FLAGS (MC_WAS_*), so list it last for a dual. Check how DS1 orders a multi-class too (captures 009-016) before changing it.

## Done when
A dual's record screen lists the new class first, as capture 016; `ds1_default_party` checks it.
