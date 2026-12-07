---
type: task
title: 'DS2 AI: heal and buff spells (Cure, Steal Breath) cast by combat script'
description: 'DS2 DSCOMBAT casts only weighted spells at the nearest enemy. Cure Critical Wounds (weight 20) is left out, and Cure Serious Wounds 171 and Steal Breath 143 weigh 0 in DS2 DSUN.EXE, so DS2 pick never casts them. Find out whether DS2 has another AI path for heals, and port it if so.'
status: draft
task_state: done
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

## Trace (agent, 2026-12-06): DS2 has no ally-heal AI
Read with `tools/x86dis16.py` and `ovr-map.py --verify` / `--json` on DS2's DSUN.EXE.
- **The AI overlay**: the spell AI at file `0x5ee00` is entry 0 of overlay segment 5 (file `0x5ee00..0x5fb41`, segtab index 174, so the far-call word is `0x570`; 13 entries, stubs `0x20 + 5i`). Its far callers are all in the combat turn routine: `0x5bcd1` (entry `0x52`), `0x5beb5` (entry `0x20`, the spell AI), `0x5bf4b` (entry `0x48`), `0x5c036` (entry `0x3e`), `0x5c317` (entry `0x57`).
- **Three casting paths, none picks an ally.** In the whole exe the cast routine (ovr24 `call far 0x608:0x89`) has 11 callers; overlay 5 holds three of them:
  - entry `0x20` (`0x5ee00`, the spell AI): pick `0x5eeb6` (weights), then the target picker `0x5ef81`, then cast;
  - entry `0x48` (`0x5f64d`, turn code at `0x5bf4b` behind flag `0x200` of word `0x308:0x1d8`): the spell comes from the caster's item (`0x630:0x20` on byte +0xe of its 0x31-byte record at `[0x19c9]`), power level min(level, 6), the same picker `0x5ef81`, then `0x630:0x34` (a charge, by its place);
  - entry `0x3e` (`0x5f404`, casters 4 and up only): the psionic AI. A random power from the psionic set (record +0x40, table `0x410:3`), id + `0xEB`, a range check, a PSP check against the 0x31 record's +2 (which it then subtracts), cast at the turn's target.
- **The target picker `0x5ef81` only aims at enemies.** It builds two allegiance masks from the caster's group byte (+0x15 of the 0x31 record): its own side (`0x71`, `0x184`, `0x608`, `0x800`) and the foes (from `0xf80`, `0xc58`, `0x964`). Then it scans a 5x5 block of cells round the current target (`0x370:0xac6`). For each cell it gets the creatures in the spell's area (`0x680:0x4d`) and scores the cell as foes' weight (word +0 of each 0x31 record) minus its own side's. It casts only at a score above 0. It never reads the spell's kind. A party-side caster (own mask `0x71`) also refuses when it would hit any of its own side. Nothing in it reads HP or chooses a hurt ally.
- **Other cast callers are not AI**: `0x5a217` casts for the active PC (`[0x445c]`, the player's cast); `0x5d2cc` fires an item's power (record at `[0x19c1]` +0x10, power < 0x148) at the attack target `[0x4206]`; `0x7511a` and `0x77cca` are in segment 20, whose entry `0x74f09` is a key/event handler (`cmp 0x69`, UI); `0x9302f` (segment 39), `0x96711` and `0x9747e` (segment 42), and `0x99caf` (segment 44) do not read the active PC or the attack target within 0x120 bytes before the call, and are not traced further (not the combat overlay).
- **What DS2 really does with the heals**: Cure Serious Wounds 171, Steal Breath 143 and Heal 211 weigh 0, so they are never cast. Cure Critical Wounds 195 (weight 20) can win the pick, and the picker then aims it at the cell with the most foe weight. So Aravinda would cast it **on the party** (it heals the target), unless `0x628:0x9d` turns it down. That routine is called for each creature in the area with the spell id negated and the power record's +0x1a, and a non-zero result drops that creature from the score. It is not traced, so it might reject a heal on a foe. The port leaves 195 out (`DS2_NOT_AT_ENEMY`).

## Open questions (user)
- **The trace is done: DS2's combat AI has no heal-an-ally path** (see above). Pick one:
  - (a) **Follow the exe**: 171, 143 and 211 are never cast. Drop that part of the ds2-dscombat success test ("Aravinda casting Cure Serious Wounds on an ally, a set-8 Templar casting Steal Breath at the party"). Cure Critical 195 stays left out, as now.
  - (b) **Port decision, ally heal**: add a DSCOMBAT block that casts 171/195/211 on a hurt ally (for example `HPPercentLT(<ally>,50)`) with a made-up chance. Steal Breath 143 also gets a made-up weight, so the success test holds. This is not in DS2.
  - (c) **Follow the exe to the letter for 195**: Aravinda casts Cure Critical Wounds at the party's cell with weight 20, as the exe's picker would (it heals the party). This needs `0x628:0x9d` traced first.
- The agent recommends (a), with 195 left out (as now). It is what DS2 does, and (c) would look like a bug to players.

**Answer (user, 2026-12-07): (b).** "a is laziness. the ai should heal you when its a good idea": a port decision, the AI heals a hurt ally when healing is worth more than attacking. The work is [ds2-ai-heal-apply](/tasks/ds2-ai-heal-apply.md) (promoted to open).

## Approach
- Trace DS2's turn AI around file `0x5ee07` (the far-call stubs and the turn routine that calls it). Look for a target choice that picks an ally, or uses the spell kind.
- If DS2 heals allies: add an ally-target block to `gemrb/baf_ds2/DSCOMBAT.baf` (for example `HPPercentLT(<ally>,50)`, then `SpellRES` on that ally) for 171, 195 and 211. Also drop `DS2_NOT_AT_ENEMY` for those spells.

## Done when
DS2's behaviour is traced. Either Aravinda heals a hurt ally in a DS2 scenario, or the user has decided that these spells stay uncast.
