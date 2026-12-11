---
type: task
title: 'Rules: level-up works for every DS class, multi-class and dual-class'
description: 'Level a PC of each DS class (fighter, gladiator, ranger, cleric, druid, preserver, thief, psionicist) and each multi-class combo through the real level-up screen, and fix what breaks.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun, tools/rules.py, tests/scenarios]
tags: [rules, ds1, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# Rules: level-up works for every DS class, multi-class and dual-class

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Context
- Known risk: GUICommon's class scans miss the psionicist (bit 21; [Character rules](/gameplay/character-rules.md)); `PatchGUICommon` covers IsDualClassed only. LUCommon (THAC0, saves, HP) may skip it too. DS1's level cap is 9.
- Spell slots ([pc-spell-slots-chargen-levelup](/tasks/pc-spell-slots-chargen-levelup.md), 2026-12-11): the port has no level-up screen yet (no GUILVL CHU); the shared `LevelUp.py` sets slots in `SaveNewSpells`, a port-made level-up must call `DSSpellbook.SetupSlots(pc)`. Until then a GUI rest refreshes them (`DSSpellbook.SetupPartySlots`).

## Do
- Scenario per class and a sample of multi-class combos: give XP, open level-up through the real button, accept, and check level, HP, THAC0, saves, proficiency and thief points, spells against the DS1 rules.
- Fix the port-side causes; file upstream tasks for engine bugs (verified for real, [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).

## Done when
Every class and the sampled combos level up correctly to 9 in scenarios; all scenarios pass.
