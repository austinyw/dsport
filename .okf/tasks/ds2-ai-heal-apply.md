---
type: task
title: 'DS2 AI: apply the heal-spell decision (Cure, Heal, Steal Breath) in DSCOMBAT'
description: 'Carry out the user''s answer in ds2-ai-heal-ally. DS2''s combat AI has no ally-heal path. Either drop the heal part of the ds2-dscombat success test (follow the exe), or add a made-up ally-heal block for 171/195/211 and a weight for Steal Breath 143.'
status: draft
task_state: proposed
priority: 4
size: S
parent: ds2-ai-heal-ally
touches: [tools/dscombat.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 AI: apply the heal-spell decision

**Filed (agent, 2026-12-06, from [ds2-ai-heal-ally](/tasks/ds2-ai-heal-ally.md)).** Waits for the user's answer there.

## Why
[ds2-ai-heal-ally](/tasks/ds2-ai-heal-ally.md) traced DS2's turn AI. Every AI cast (weighted spells, the caster's item, psionics) aims at the cell with the most foe weight (picker file `0x5ef81`). No path picks a hurt ally. Cure Serious Wounds 171, Steal Breath 143 and Heal 211 weigh 0, so DS2 never casts them. The ds2-dscombat success test expects Aravinda to heal an ally and a set-8 Templar to cast Steal Breath.

## Approach (by the user's answer)
- (a) Follow the exe: no code change. Remove the heal/Steal Breath part from the ds2-dscombat success test. Add a note to `.okf/gameplay/creature-spell-sets.md` ("DS2 casting AI").
- (b) Port decision: in `tools/dscombat.py`, write an ally block into `gemrb/baf_ds2/DSCOMBAT.baf` that casts 171/195/211 on an ally under 50% HP (`HPPercentLT`). Mark it as a port decision in the concept. Give Steal Breath 143 a made-up weight in the pick. Update `--selftest`, which checks `DS2_WEIGHTS` against the exe, so it allows the override. Add a DS2 scenario in which Aravinda heals a hurt ally.
- (c) Follow the exe for 195: first trace `0x628:0x9d`, which the picker calls for each creature in the area and which can drop a creature from the score. Then cast 195 at the foes' cell if that routine allows it.

## Done when
The user's choice is in the code or the docs. For (b), a DS2 scenario shows Aravinda healing a hurt ally, and `harness.py --all --ds2` passes.
