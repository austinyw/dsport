---
type: task
title: 'DS2 AI: apply the heal-spell decision (Cure, Heal, Steal Breath) in DSCOMBAT'
description: 'Carry out the user''s answer in ds2-ai-heal-ally. DS2''s combat AI has no ally-heal path. Either drop the heal part of the ds2-dscombat success test (follow the exe), or add a made-up ally-heal block for 171/195/211 and a weight for Steal Breath 143.'
status: draft
task_state: open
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
**User's answer (2026-12-07): (b).** "a is laziness. the ai should heal you when its a good idea." So not a flat HP line: heal when it is the better move than attacking, e.g. an ally low enough that the heal matters (scaled to the spell's heal amount, no overheal waste) and still worth saving, weighed against the caster's best attack this round; pick the most hurt ally in range. State the rule in the concept as a port decision.
- (a) ~~Follow the exe~~: rejected by the user.
- (b) Port decision: in `tools/dscombat.py`, write an ally block into `gemrb/baf_ds2/DSCOMBAT.baf` that casts 171/195/211 on a hurt ally (the "good idea" rule above, not just `HPPercentLT(<ally>,50)`). Mark it as a port decision in the concept. Give Steal Breath 143 a made-up weight in the pick. Update `--selftest`, which checks `DS2_WEIGHTS` against the exe, so it allows the override. Add a DS2 scenario in which Aravinda heals a hurt ally.
- (c) ~~Follow the exe for 195~~ (not chosen): first trace `0x628:0x9d`, which the picker calls for each creature in the area and which can drop a creature from the score. Then cast 195 at the foes' cell if that routine allows it.

## Done when
The user's choice is in the code or the docs. For (b), a DS2 scenario shows Aravinda healing a hurt ally, and `harness.py --all --ds2` passes.
