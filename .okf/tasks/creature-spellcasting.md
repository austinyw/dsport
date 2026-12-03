---
type: task
title: 'Creatures with a DS spell set cast nothing (Celgor only punches)'
description: 'Monster CREs are class 0 and their DS spell sets (character record +0x3E) are not converted, so spell-casting creatures fight with their 1d2 natural attack. Celgor, a level-9 defiler, cannot hurt the rampager and loses the arena bout DS has him win.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [.okf/gameplay/creature-spell-sets.md]
tags: [combat, creatures, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T07:00:00Z
---

# Creatures with a DS spell set cast nothing (Celgor only punches)

## Goal
Creatures whose DS record has a spell set (or psionic set) cast their spells in combat through GemRB's native spellbook and AI, so a caster fights like one.

## Context
- Found by [combat-pacing](/tasks/combat-pacing.md) (2026-12-01). The first arena bout (`actions.arena_bout`, scenario `bout_pacing`): Celgor (object 296, "Defiler", classes [[18, 9]], spell_set 1, HP 18, THAC0 18, natural attack 1d2) against the rampager (HP 72, AC -4, THAC0 7, 2d6 twice a round) and two sligs. With DEX 25 / AC -9 from REQUEST 14 he survives a few rounds, but his fist needs a natural 20 against AC -4, so the rampager always wins. [arena-celgor-stats](/tasks/arena-celgor-stats.md) says DS has Celgor win.
- `actors.ActorBuilder.build` writes no class (CRE 0x273 = 0) and no spells; `monsters.json` has `spell_set` / `psionic_set` (ds1_parsers). What a spell set holds (DSUN.EXE) is not researched yet.
- Generic AI: `gemrb/baf/DSCOMBAT.baf` only attacks the nearest enemy.
- Native first: CRE known/memorised spells + a casting block in the AI script (or GemRB's own AI scripts), DS spells as SPL ([Working rules](/project/working-rules.md)). Monster CREs are class 0 on purpose ([Character rules](/gameplay/character-rules.md): wspatck); a caster may need its class for spell slots.

## Approach
Split when picked up: (1) find what a DS spell set lists (exe / GPL); (2) convert DS spells the casters use to SPL; (3) write them into the CREs and give DSCOMBAT a cast block.

## Done when
`bout_pacing` (or a new scenario) shows Celgor casting at the rampager, and the bout's outcome matches DS.

## Outcome (2026-12-02)
Split as the Approach says; this task did step (1).
- What the sets hold, read from DSUN.EXE and checked against yuan-ti's tables: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md). Celgor's set 1 is Magic Missile, Fireball, Melf's Acid Arrow, Ice Storm, Cone of Cold.
- Follow-ups: [creature-spell-spl](/tasks/creature-spell-spl.md) (step 2) → [creature-spell-memorize](/tasks/creature-spell-memorize.md) (step 3, CRE) → [creature-spell-ai](/tasks/creature-spell-ai.md) (step 3, DSCOMBAT; carries this task's "Done when"). Psionic sets: [creature-psionic-sets](/tasks/creature-psionic-sets.md) (later).
