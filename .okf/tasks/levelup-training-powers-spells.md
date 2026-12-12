---
type: task
title: 'Level-up: offer DS1''s Training picks (new psionic powers and spells)'
description: 'DS1 shows a Training box at a level-up that offers new spells or psionic powers to pick (manual p5); the port''s level-up window (DSLevelUp) raises levels, HP, THAC0, saves, lore, proficiencies and thief skills but offers no new power or spell.'
status: draft
task_state: done
verify: [levelup_party1, levelup_party3, levelup_party6, ds2_levelup_party, levelup_party2, levelup_cleric_ranger]
parent: rules-level-up-all-classes
priority: 4
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSLevelUp.py, gemrb/GUIScripts/darksun/DSCharGenScreens.py, tools/levelup_scenarios.py, tests/scenarios]
tags: [rules, psionics, spells, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T13:00:00Z
---

# Level-up: offer DS1's Training picks (new psionic powers and spells)

**Proposed (agent, 2026-12-11):** found while working [rules-level-up-all-classes](/tasks/rules-level-up-all-classes.md).

## Context
- [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md) "Level-up" row: DS1 levels automatically and then offers picks in a Training box; the port took BG2's screen, with the DS picks still open.
- A psionicist who reaches level 9 keeps the three powers it started with; DS1's rule for how many powers a level gives is not in the concepts yet ([Psionics](/gameplay/psionics.md)).

## Do
- Find DS1's powers-per-level and spells-known rules (DSUN.EXE, the manual), add a Powers (and Spells, if DS1 gives picks) button to the level-up window, and check them in the levelup_* scenarios.

## Justification
Without it a psionicist or wild talent never learns a new power after creation.

## Result (2026-12-12)
**Result:** done. A psionicist gets one new psionic power per psionicist level gained at a level-up, picked through the level-up window's Powers button; no spell picks (the port keeps BG2's spellbook).
- Rule (already in [Psionics](/gameplay/psionics.md) "Level-up", from DSUN.EXE `8CCC:0A0E`, WIND 17501): one pick per psionicist level, a new power or a known one a rank higher. The port has no ranks ([psionics-power-ranks](/tasks/psionics-power-ranks.md), open, now points at the picks), so a pick is a new power; picks are capped at the powers not yet known. A wild talent gets none (no psionicist levels, as DS1).
- Spells: DS1's Training box offers known-spell picks only under DS1's known-spells/casts model, which the user rejected ([ds-spell-known-casts](/tasks/ds-spell-known-casts.md)); under BG2's book a preserver learns from scrolls and a priest knows every spell of its levels, so there is nothing to pick.
- Code: `DSLevelUp.Powers` / `PowerPicks` / `PowerItems` / `OpenPowers`, plan key `powers`, `Commit(..., powers)` learns them with `LearnSpell` (as chargen; DSPsionics readies them on first sight); `DSCharGenScreens` allocator mode `powers` (`_RedrawPowers`, Done stores `draft["powers"]`). The Powers button (control 24) sits top right of the window: the bottom row has no room for a fifth button.
- Checks: `tools/levelup_scenarios.py` presses Powers for each psionicist and checks known powers grew by min(psionicist levels gained, powers left). Party 1 Kitik psionicist 3 -> 9: picks +6, powers +6; party 3 PC 3 fighter/psionicist 2 -> 9: +7; party 6 K'Ratchek F/D/Psi 2 -> 9: +7. Shots `<scenario>_window_pc<n>` (the button) and `<scenario>_powers_pc<n>` (the allocator, "Picks left: 0 / 6", Done enabled).
- FYI: the allocator's row buttons are proficiency-sized, so long power names wrap or clip in the row (e.g. "ENERGY CONTAINMENT"); the full name shows in the description pane of the selected row.
