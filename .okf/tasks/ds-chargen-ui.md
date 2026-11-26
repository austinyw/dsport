---
type: task
title: 'DS chargen screens'
description: 'Full BG2-style character creation for the darksun game type: race, class, abilities, proficiencies/thief skills, psionics (stubbed), portrait (DS1/DS2 sets).'
status: draft
task_state: open
priority: 3
size: L
depends_on: [/tasks/ds1-party-chargen.md]
touches: [gemrb/GUIScripts/darksun/]
tags: [chargen, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T14:00:00Z
---

# DS chargen screens

## Goal
After the pregens work: let the player build the party themselves, BG2-style, with DS1 options ([Port decisions](/decisions/port-decisions.md)). Psionics must be choosable here (wild talent, disciplines) even while their effects are stubbed; the full psionics build is Phase 4 ([Phase 4](/tasks/phase-4-rules-ui.md)). Portrait picker offers the DS1 and DS2 sets.

## Approach
- Rule tables and their limits: [Character rules](/gameplay/character-rules.md) (DS1 roll best of 4 x 4d4+4 + racial mod; mul male / thri-kreen female only; override GUICommon multi-bit scans past bit 15 for the psionicist; kitless PCs get IE_KIT 0).
Reuse GemRB's BG2 chargen GUIScripts logic where it only needs 2DAs; the demo game type has no chargen art, so screens start on demo widgets. Split into smaller tasks (one per screen) before starting.

## Done when
New game → custom party of four → the arena pen; a scenario drives chargen once.

## Depends on
- [DS1 party creation (pregens)](/tasks/ds1-party-chargen.md).
