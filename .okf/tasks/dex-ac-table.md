---
type: task
title: 'DEX AC and missile adjustment: the port ships an empty dexmod.2da'
description: 'GemRB takes DEX AC (and missile to-hit, reaction) from dexmod.2da; the port uses the demo stub, so nobody gets a DEX adjustment. Write the AD&D table and settle whether DS monster AC already includes DEX.'
status: draft
task_state: done
verify: [ds2_new_game, pregen_gladiator, rule_tables]
parent: ds2-default-party-start-state
priority: 4
size: M
depends_on: []
touches: [tools/rules.py, gemrb/GUIScripts/darksun/SetupGame.py, tests/scenarios/ds2_new_game.json, .okf/engine/gemrb-facts.md]
tags: [rules, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DEX AC and missile adjustment: the port ships an empty dexmod.2da

**Opened (agent, 2026-12-06):** found by [ds2-default-party-start-state](/tasks/ds2-default-party-start-state.md).

## Finding
- GemRB 0.9.5 `Actor::GetDexterityAC` returns `GetDexterityBonus(STAT_DEX_AC, DEX)`, read by `Interface::ReadAbilityTable("dexmod", 3 columns: reaction, missile, AC; rows = DEX 0-25)` (`core/Interface.cpp:140`, `:157`). The built game's `override/dexmod.2da` is the demo stub (`DEFAULT *`, one row), so every column reads 0: `GetCombatDetails(pc, 0)['AC']['Dexterity']` is 0 for all four DS2 pregens (DEX 21, 17, 21, 15).
- DS2's default party (captures "Default party") has AC 4 2 0 5. The port gives 9 5 5 5 without DEX. AD&D 2e DEX AC (15 -1, 16 -2, 17 -3, 18-20 -4, 21-23 -5, 24-25 -6) makes Ar'Anda 4, Terrannus 2, Thy'rokh 0: all three match. Gerakis would be 4 with the port's gladiator -2 (CLABGLAD); 10 - 1 (DEX) - 2 (brigandine) - 1 (legs) = 6 without it. Neither is 5, so check the gladiator AC rule as well.
- The roster's combat block +0x12 is 10 (thri-kreen 5) for all four. The stored AC leaves out DEX and armour, so DSUN.EXE adds DEX at run time. Whether a monster record's AC (`actors.ds_ac`) has DEX in it is not known. If it does, a DEX table counts it twice for monsters.

## Do
- Check in DSUN.EXE (DS1 and DS2) how displayed AC is made from the stored AC, DEX and items. Also check whether monster AC already has DEX in it.
- Write `dexmod.2da` from `tools/rules.py` (all three columns, DS1's DEX table if the exe has one, else AD&D's). If monster AC includes DEX, compensate in `actors` (e.g. add back the DEX AC).
- Settle Gerakis's 5: is the gladiator AC bonus a DS2 rule?
- `ds2_new_game`: change the AC check from "Total - Dexterity == 9 5 5 5" to "Total == 4 2 0 5".

## Done when
`ds2_new_game` checks AC 4 2 0 5 and passes, and the full DS1 and DS2 suites still pass.

## Result (2026-12-06)
Added `DEXMOD.2DA` (columns `REACTION`, `MISSILE`, `AC`, rows 0..25) to `tools/rules.py` (`str_tables`), reading DSUN.EXE's 26-byte missile/reaction (`0x4913c` DS1 / `+DS2_STR_SHIFT` DS2) and AC (`0x49156`) tables directly. Confirmed DS1/DS2 monster records store base AC without DEX (`DSUN.EXE` `compute_AC` adds DEX AC at runtime, matching GemRB `Actor::GetDexterityAC`, and `actors.py` defaults `dex=0` to 10), so monsters need no compensation. Settled Gerakis's AC 5: `GemRB.CreatePlayer` already applies `CLABGLAD` when loading a pregen CRE with `IE_KIT`, so `SetupGame.CreateParty` calling `GUICommon.ResolveClassAbilities` was applying `DSGLADAC` a second time (-2 instead of -1); removed the duplicate call in `gemrb/GUIScripts/darksun/SetupGame.py` and switched `GLAD_ABILITIES` (`DSGLADPF`/`DSGLADAC`) to `timing=9` (permanent after death) in `tools/rules.py`. Documented both in `.okf/engine/gemrb-facts.md`. Updated `tests/scenarios/ds2_new_game.json` to assert `Total == [4, 2, 0, 5]` (matching the DS2 captures). DS1 `harness.py --all` 152/152 (`pregen_gladiator` and `rule_tables` PASS), DS2 `harness.py --all --ds2 -j 2` 23/25 (`ds2_new_game` PASS; the 2 failures `ds2_death_clone_loot` and `ds2_death_give` are pre-existing D2RG44 timeouts in main's DS2 baseline).
