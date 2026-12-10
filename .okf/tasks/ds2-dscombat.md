---
type: task
title: 'DS2 build: DSCOMBAT picks DS2 spells'
description: 'DSCOMBAT (tools/dscombat.py) rolls SpellWeights for DS1''s 18 set spells by DS1 SPIN id. DS2 casters now memorise DS2 ids (DSSP<DS2 id>), so DS2 needs its own weights and resrefs for the spells in its 13 sets.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/ds2-spell-spl.md]
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tools/build_game.py]
tags: [ds2]
verify: [ds2_dscombat_draxan, ds2_dscombat_cure_serious, ds2_dscombat_steal_breath]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 build: DSCOMBAT picks DS2 spells

**Filed (agent, 2026-12-04, from [ds2-spell-set-table](/tasks/ds2-spell-set-table.md)).**

## Goal
DS2 casters (Draxan, VA Members, Templars) pick and cast their DS2 set spells in combat the way DS does.

## Approach
- DS2 creatures get the same `DSCOMBAT` script, which checks `HaveSpellRES` for DS1 resrefs. After [ds2-spell-spl](/tasks/ds2-spell-spl.md) writes DS2 SPLs, generate a DS2 variant (its own name or a per-game BAF) from the DS2 sets (`creature_spells.CastRules('ds2').sets`, table in `.okf/gameplay/creature-spell-sets.md` "DS2 creature spell sets") and DS2's weights (find DS2's SpellWeights table in DSUN.EXE, as for DS1's 174-entry table).
- Until then a DS2 caster whose memorised resref matches a DS1 name in DSCOMBAT (DSSP009, 028, 033, 054, 059 ...) tries a `SpellRES` with no SPL in the DS2 build (GemRB `GSUtils.cpp` logs "Spell couldn't be found"); check it does not stall the creature's melee.

## Done when
A DS2 scenario shows Draxan casting a set-7 spell at the party.

Moved from [ds2-spell-effects](/tasks/ds2-spell-effects.md) (user, 2026-12-06): a DS2 scenario shows Aravinda casting Cure Serious Wounds on an ally and a set-8 Templar casting Steal Breath at the party, through their combat scripts (no `ForceSpellRES`), and the spells' effects land.

## Result (agent, 2026-12-06)
- **DS2's weights**: DS2 DSUN.EXE segtab entry `0x310` (file `0x41980`, 235 signed bytes, `[SPIN id - 1]`). It was found by DS1's pattern (Magic Missile 40 at +8, Fireball 63 at +27, Lightning Bolt 47 at +32), and its readers were confirmed: the roll at file `0x5ef2e` (`mov dx,0x310; mov es,dx; mov al,es:[si]`, `rand() * w / 0x8000`) and `|w|` at `0x5ef63`. The pick loop at `0x5eeb6` starts at best roll **0** and needs a strictly higher roll, so a weight-0 spell is never cast, and a roll of 0 never wins (DS1's port: any roll).
- `tools/dscombat.py` now writes `gemrb/baf_ds2/DSCOMBAT.baf` too: DS2 weights, the sets' order for ties, and pick blocks that need `DSRnnn` > 2. `build_game.compile_game` compiles it over DS1's for DS2. DS1's `DSCOMBAT.baf` is byte-identical.
- `dscombat.py --selftest` checks the 50 DS2 set-spell weights against the exe. It simulates set 7 (first picks: Flame Strike 0.48, Dispel Magic 0.27, Entangle 0.25, Magic Stone 0.001), set 8 and set 4 against DS2's rule.
- Scenario `ds2_dscombat_draxan` passes 5/5. A hostile Draxan (D1C00208, set 7) created next to the party in D2RG32 cast Dispel Magic once and Flame Strike twice in about 18 s. It cast no weight-0 spell and no DS1-only pick. `harness --prove`: main's game FAIL (DS1's DSCOMBAT lists only 120 of set 7), this build PASS.
- Suite: DS1 136/136; DS2 19/21, and both failures (ds2_death_give, ds2_journal_end) also fail in main's baseline. In one `--all -j4` run, ds2_faction_staged and creature_spell_pick failed (the DS1 override is byte-identical to main's). They passed alone (4 of 4) and in the next full runs.
- Port decision: Cure Critical Wounds (195, weight 20) is left out of DSCOMBAT, because the script's only target is the nearest enemy.

## Answer (user, 2026-12-07)
**Option 2, a port decision:** give Cure Serious Wounds (171) and Steal Breath (143) a weight, and give heals an ally target, so Aravinda heals an ally and a set-8 Templar casts Steal Breath at the party through their combat scripts. Say in the code and in creature-spell-sets.md that this departs from DS2 DSUN.EXE's weight 0. If [ds2-ai-heal-ally](/tasks/ds2-ai-heal-ally.md) finds DS2's own heal path, prefer that.

## Result (agent, 2026-12-10): the moved success test
Option 2 itself was built by [ds2-ai-heal-apply](/tasks/ds2-ai-heal-apply.md) (heal blocks `DS2_HEALS`, Steal Breath port weight 30 `DS2_PORT_WEIGHTS`, both marked as port decisions in `tools/dscombat.py` and creature-spell-sets.md). This round adds the two scenarios for this task's "Done when", both through the creatures' own DSCOMBAT (no `ForceSpellRES`):
- `ds2_dscombat_steal_breath`: a hostile set-8 Templar (D1C00192) created near the party in D2RG32 cast Steal Breath (`DSC143` = 1, alongside Bestow Curse 2 and Cause Serious Wounds 2) and Player2 was silenced (`IE_STATE_ID & 0x1000`). Passes (2 runs: 49 s, 48 s).
- `ds2_dscombat_cure_serious`: Aravinda with only Cure Serious Wounds memorised (one priest level-4 slot by script, as `ds2_ai_heal_ally`; her record gets none, [ds2-aravinda-spell-slots](/tasks/ds2-aravinda-spell-slots.md)) healed Player1 from 1 to 16 HP (`DSH171` = 1; 1 + 2d8+1). Passes.
- `harness --prove`: main's game passes too (ds2-ai-heal-apply is merged), so both carry `covers_existing`.
- Draxan set 7 is still `ds2_dscombat_draxan`.
- After merging main (2026-12-10), [ds2-aravinda-spell-slots](/tasks/ds2-aravinda-spell-slots.md) gives Aravinda built priest slots (Heal, Cure Critical Wounds), so she cast Heal (Player1 1 -> 48 HP) and the scenario failed 2 of 2. The scenario now unmemorises all her priest spells (levels 1-7) before the one Cure Serious slot; it passes again.

## Open question (answered above)
The part of "Done when" moved here from ds2-spell-effects can't be met while the port follows DS2's exe. Aravinda casting Cure Serious Wounds (171) and a set-8 Templar casting Steal Breath (143) both have SpellWeight **0** in DS2 DSUN.EXE, so DS2's pick (`0x5eeb6`) never casts them. Which way should the port go?
1. Follow the exe: these spells stay uncast, and that part of "Done when" is dropped.
2. Port decision: give them a weight (and give heals an ally target), so the scenario can show them.
Before choosing, it may be worth tracing whether DS2 has a separate heal-an-ally path (caller of `0x5ee07`). That trace, and the ally-heal block, are filed as [ds2-ai-heal-ally](/tasks/ds2-ai-heal-ally.md).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED task-state ds2-dscombat ds2-dscombat: merge refused (nothing merged): task ds2-dscombat: task_state is 'in-progress' on the branch; it must not reach main as that. Set `task_state: done` and add a Result line (or needs-user / open with the reason), commit in the worktree, then finish again.
