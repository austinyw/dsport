---
type: task
title: 'Level-up: mark a PC who can level on its portrait'
description: 'BG2 marks a portrait when its PC can level up; the port''s portrait column (DSPortraitColumn replaces PortraitWindow.UpdatePortraitWindow) shows no mark, so only the record window''s Level Up button tells the player.'
status: draft
task_state: done
verify: [levelup_portrait_flag, ui_portrait_column, ds2_ui_portrait_column]
parent: rules-level-up-all-classes
priority: 5
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, tests/scenarios]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T13:00:00Z
---

# Level-up: mark a PC who can level on its portrait

**Proposed (agent, 2026-12-11):** found while working [rules-level-up-all-classes](/tasks/rules-level-up-all-classes.md).

## Context
- `DSLevelUp.CanLevelUp(pc)` answers it (and is `LUCommon.CanLevelUp` since rules-level-up-all-classes); the shared PortraitWindow drew the flag, the port's column does not call it.
- DS1 levels automatically (no mark needed there), so the look is a port choice: a small icon or text on the HP line.

## Justification
A player who never opens the record does not learn that a PC can level, so the party fights below its level.

## Result
**Result (2026-12-12):** done. `DSPortraitColumn.Update` shows a gold "UP" (label `LEVEL_BASE + pc`) in the free strip left of the top of a PC's frame and adds "Can level up" to its tooltip when `DSLevelUp.CanLevelUp(pc)` (not for the dead); the engine's `pcf_xp` already runs `LUCommon.CanLevelUp` and sets EF_PORTRAIT, so it shows on XP gain. A label over the face or frame never draws (tried several sizes, texts and colours, and a window move), and the DS font's "+" is a 3 px dot, hence "UP" beside the face. Scenario `levelup_portrait_flag` (DS1).
