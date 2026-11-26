---
type: task
title: 'DS rule tables (races, classes, abilities)'
description: 'Native 2DAs for DS1 races and classes (incl. multi-class combos), racial ability limits and BG2-style stat rolling.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/rules.py, tools/build_game.py, tools/gen_ids.py, gemrb/override/trigger.ids]
tags: [chargen, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:00:00Z
---

# DS rule tables (races, classes, abilities)

## Goal
Result (2026-11-26): tools/rules.py (run by build_game.py) writes the BG2-style chargen tables and class/race/kit ids from DS1 data (exe masks, racial modifiers, XP rows, the multi-class grid; manual requirements): preserver = MAGE, gladiator = fighter kit, psionicist = CLASS13 (ID 22), 55 class IDs incl. every DS1 multi and human dual pair. Scenario `rule_tables` reads them back from GUIScript and the engine (LevelInClass). Details and limits: [Character rules](/gameplay/character-rules.md); saves/THAC0/spell slots moved to [Class progression tables](/tasks/ds-class-progression.md).

User decision (2026-11-26): DS1's options with BG2-style building. The darksun game type gets DS1's races (human, dwarf, elf, half-elf, half-giant, halfling, mul, thri-kreen) and classes (incl. DS1's multi-class combos) in GemRB's native tables, with BG2's chargen limits and rolling. The pregen parties need dual-class too (BG2 rule: humans only, unless DS1 says otherwise), so include the dual-class tables/flags.

## Context
[Port decisions](/decisions/port-decisions.md) (rules direction, setting content as is); GemRB's own docs in `doc/en` for the chargen 2DAs (races.2da, classes.2da, abracerq/abclsreq/abracead, clsrcreq, hpclass, xplevel, etc.). Check what the GUIScripts and core read before inventing tables.

## Done when
The tables load in the darksun game type without errors; a scenario (or script check) reads race/class/ability limits back from the engine.

## Depends on
- Nothing: this task can start now.
