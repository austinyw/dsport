---
type: task
title: 'DS2: Haste hits any side in its area (book rule), and the AI aims it so'
description: 'DS2 DSSP030 Haste explodes through DSPA160, an allies-only circle; the book (PHB p307) hastes 1 creature/level in the area, any side. Needs a new circle shape (everyone, caster included) and dscombat aiming that does not haste the enemy.'
status: draft
task_state: proposed
parent: ds2-spell-target-filters
priority: 4
size: S
touches: [tools/spells.py, tools/dscombat.py]
tags: [rules, spells, ds2, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2: Haste hits any side in its area (book rule)

## Context
[ds2-spell-target-filters](/tasks/ds2-spell-target-filters.md) built Charm Person's person rule and left Haste. DS2's Haste 30 is `DS2_AREA` `('A', 160)`: PRO area flags `PAF_ALLIES` 0xC0, caster included (no `PSF_IGNORE_CENTER`). PHB p307: 1 creature/level in a 40-ft cube, closest to the centre first, any side. Slow 37 is already `('B', 160)` (everyone but the caster), which is the book's any side; neither 1/level cap nor closest-first exists in GemRB's area projectiles.

## Why
User decision 2026-12-11 (ds1-spell-target-filters): spells follow the books' target rules.

## Approach
1. `spells.pro`: a new shape (e.g. 'O': everyone, caster included: `0x0c` = 0, area flags 0) and Haste 30 on it.
2. `dscombat.area_reach` / the aim rules treat 'A' as never aimed at an enemy. An any-side buff must be aimed where no enemy of the caster is within reach (the opposite of the burst rule), or the AI hastes the party. Decide that aim rule (user question if the book plus the AI cost is unclear: an AI caster in melee would haste its foes).
3. Update `ds2_spell_conditions` (it checks Haste through DSPA160) and the `selftest`.

## Done when
A DS2 scenario shows Haste hasting a hostile standing in the area, and the AI cast still hastes only its own side in an ordinary fight.
