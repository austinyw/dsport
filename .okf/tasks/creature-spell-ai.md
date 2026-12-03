---
type: task
title: 'DSCOMBAT casts memorised spells; Celgor wins the first arena bout'
description: 'Give the generic creature AI script a casting block so creatures with memorised DS spells cast them at enemies, then check the first arena bout (bout_pacing) against DS.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/creature-spell-memorize.md]
touches: [gemrb/baf/DSCOMBAT.baf, gemrb/override/trigger.ids, tools/gen_ids.py, tests/scenarios/bout_pacing.json, tests/scenarios/arena_opening.json, .okf/gameplay/creature-spell-sets.md]
tags: [combat, creatures, spells, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# DSCOMBAT casts memorised spells; Celgor wins the first arena bout

## Goal
Creatures with memorised spells cast them in combat through GemRB's own AI (`HaveSpell` / `Spell` blocks), so Celgor casts at the rampager.

Result (2026-12-02): DSCOMBAT casts the set spells in a fixed order with `ForceMarkedSpell(1) HaveSpellRES` → `ForceSpellRES(...,0) RemoveSpellRES` (why not `SpellRES`, and the HaveSpellRES marked-spell bug: [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Casting AI"). `bout_pacing` checks Celgor's spell damage and that he wins (rampager dead, Celgor alive; 4 of 4 runs, 28-31 s); `arena_opening` now checks spell damage instead of a staff swing. All 105 scenarios pass. Follow-ups: creature-spell-weights, spellres-bout-stuck, upstream-havespellres-marked.

## Context
- `gemrb/baf/DSCOMBAT.baf` only attacks the nearest enemy. Native first: BG2-style `HaveSpell(...)` + `Spell(NearestEnemyOf(Myself), ...)` blocks, or a GemRB generic caster script if one fits.
- DS's AI picks spells by weight (`SpellWeights`, yuan-ti `CreatureRules.cs`) and target type; a fixed order (strongest damage spell first) is enough here. File a task to port the weights if the fights feel off.
- The bout: [combat-pacing](/tasks/combat-pacing.md), scenario `bout_pacing` (`actions.arena_bout`): Celgor (defiler 9, HP 18) against the rampager (HP 72, AC -4) and two sligs. [arena-celgor-stats](/tasks/arena-celgor-stats.md): DS has Celgor win.
- Memorised casts (creature-spell-memorize, 2026-12-02): every caster CRE has its set memorised, counted at full HP ([Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Memorised casts"); scenario `creature_spell_memorize`. DS counts them the first time the AI asks, scaled by current / record HP: a creature hurt before its first cast gets fewer. `creature_spells.CastRules.casts(m, hp=)` has the rule if the script should trim them (e.g. `RemoveSpell` on first combat round); probably not worth it. Rogue Shaman, Vrock and the Wyverns know spells but have 0 casts.
- History and the original report: [creature-spellcasting](/tasks/creature-spellcasting.md).

## Done when
`bout_pacing` (or a new scenario) shows Celgor casting at the rampager in the log, and the bout's outcome matches DS.
