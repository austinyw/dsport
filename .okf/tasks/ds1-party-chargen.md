---
type: task
title: 'DS1 party creation'
description: 'Replace the demo protagonist with a DS1 party: create four characters (IWD-style) with DS races and classes.'
status: draft
task_state: needs-user
priority: 2
size: L
depends_on: []
touches: [gemrb/GUIScripts/darksun/, gemrb/override/*.2da]
tags: [chargen, ui, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# DS1 party creation

## Goal
A new game starts with a four-character DS party ([idea](/ideas/four-character-party.md)).

## Questions for the user (2026-11-26)
GemRB ships BG/IWD chargen scripts, but they need those games' CHU/MOS art and rule 2DAs; the demo game type has no chargen, so DS chargen is a new UI plus DS rule tables (overlaps [Phase 4](/tasks/phase-4-rules-ui.md)).
1. Scope first: a simple placeholder chargen (name, race, class, rolled stats, portrait; demo widgets) now, the full DS-style screens later? Or pre-generated parties first?
2. Rules: DS1's races (human, dwarf, elf, half-elf, half-giant, halfling, mul, thri-kreen) and classes (incl. multi-class combos) as DS1 has them, with DS1 stat rolling, or BG2-leaning limits per the rules decision?
3. Psionics at chargen (wild talent, disciplines): include now (faked per the psionics decision) or leave for Phase 4?
4. Portraits: DS1's own portrait art (upscaled), or placeholders?

## Done when
New game → chargen x4 → the arena pen with that party.

## Depends on
- Nothing: this task can start now.
