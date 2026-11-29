---
type: task
title: 'DS chargen screens'
description: 'Full BG2-style character creation for the darksun game type: race, class, abilities, proficiencies/thief skills, psionics (stubbed), portrait (DS1/DS2 sets).'
status: draft
task_state: done
priority: 3
size: L
depends_on: [/tasks/ds1-party-chargen.md, /tasks/chargen-tables.md, /tasks/chargen-hub.md, /tasks/chargen-race-class.md, /tasks/chargen-abilities-skills.md, /tasks/chargen-psionics-portrait.md]
touches: []
tags: [chargen, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:00:00Z
---

# DS chargen screens

## Goal
After the pregens work: let the player build the party themselves, BG2-style, with DS1 options ([Port decisions](/decisions/port-decisions.md)). Psionics must be choosable here (wild talent, disciplines) even while their effects are stubbed; the full psionics build is Phase 4 ([Phase 4](/tasks/phase-4-rules-ui.md)). Portrait picker offers the DS1 and DS2 sets.

**Result (2026-11-29):** All five subtasks (`chargen-tables`, `chargen-hub`, `chargen-race-class`, `chargen-abilities-skills`, `chargen-psionics-portrait`) are complete. End-to-end scenario `custom_party_chargen` builds a diverse custom party of four across all 8 chargen subscreens from `Start.py` -> Custom party and enters `D1RG2A`.

## Approach
- Rule tables and their limits: [Character rules](/gameplay/character-rules.md) (DS1 roll best of 4 x 4d4+4 + racial mod; mul male / thri-kreen female only; override GUICommon multi-bit scans past bit 15 for the psionicist; kitless PCs get IE_KIT 0).
Reuse GemRB's BG2 chargen GUIScripts logic where it only needs 2DAs; the demo game type has no chargen art, so screens start on demo widgets. Split into smaller tasks (one per screen) before starting.

## Done when
New game → custom party of four → the arena pen; a scenario drives chargen once.

## Split (2026-11-28)
Umbrella task: done when its five subtasks are:
1. [Chargen tables, psionic SPLs and rules helper](/tasks/chargen-tables.md)
2. [Chargen UI shell, party formation and hub](/tasks/chargen-hub.md)
3. [Chargen screens: gender, race, class and alignment](/tasks/chargen-race-class.md)
4. [Chargen screens: abilities, proficiencies and thief skills](/tasks/chargen-abilities-skills.md)
5. [Chargen screens: psionics, portraits (DS1/DS2), name and full party](/tasks/chargen-psionics-portrait.md)

## Depends on
- [DS1 party creation (pregens)](/tasks/ds1-party-chargen.md) and the five subtasks above.
