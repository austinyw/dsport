---
type: task
title: 'DS2 AI: heal and buff spells (Cure, Steal Breath) cast by combat script'
description: 'DS2 DSCOMBAT casts only weighted spells at the nearest enemy. Cure Critical Wounds (weight 20) is left out, and Cure Serious Wounds 171 and Steal Breath 143 weigh 0 in DS2 DSUN.EXE, so DS2 pick never casts them. Find out whether DS2 has another AI path for heals, and port it if so.'
status: draft
task_state: proposed
priority: 4
size: M
parent: ds2-dscombat
touches: [tools/dscombat.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 AI: heal and buff spells cast by combat script

**Filed (agent, 2026-12-06, from [ds2-dscombat](/tasks/ds2-dscombat.md)).**

## Why
DS2's own data says these spells are never cast. The 235-byte SpellWeights table in DS2 DSUN.EXE (file `0x41980`) gives Cure Serious Wounds 171 and Steal Breath 143 a weight of 0. The pick loop (file `0x5eeb6`) starts at best roll 0 and only takes a roll that is strictly higher, so DS2's general spell AI never casts a weight-0 spell. That clashes with the success test the user moved into ds2-dscombat from ds2-spell-effects: "Aravinda casting Cure Serious Wounds on an ally and a set-8 Templar casting Steal Breath at the party, through their combat scripts".

## Open questions (user)
- Should the port follow the exe, so these spells are never cast and that part of the success test is dropped? Or should it give them a made-up weight (a port decision), so the success test holds?
- Does DS2 have a second AI path, for example a "heal a hurt ally" branch in the same overlay as `0x5ee07` (its caller and the turn routine are not traced)? Trace the caller of `0x5ee07` before deciding.

## Approach
- Trace DS2's turn AI around file `0x5ee07` (the far-call stubs and the turn routine that calls it). Look for a target choice that picks an ally, or uses the spell kind.
- If DS2 heals allies: add an ally-target block to `gemrb/baf_ds2/DSCOMBAT.baf` (for example `HPPercentLT(<ally>,50)`, then `SpellRES` on that ally) for 171, 195 and 211. Also drop `DS2_NOT_AT_ENEMY` for those spells.

## Done when
DS2's behaviour is traced. Either Aravinda heals a hurt ally in a DS2 scenario, or the user has decided that these spells stay uncast.
