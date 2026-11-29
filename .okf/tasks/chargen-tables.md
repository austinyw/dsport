---
type: task
title: 'Chargen tables, psionic SPLs and rules helper'
description: 'Add ALIGNS/ALIGNMNT/DSPSION 2DAs, all 34 stub psionic SPLs, clean DSBASE.CRE template, GUICommon psionicist multi-bit fix, and DSCharGenRules.py PC finalizer.'
status: draft
task_state: done
priority: 3
size: M
depends_on: [/tasks/ds1-party-chargen.md]
touches: [tools/rules.py, tools/pregens.py, gemrb/GUIScripts/darksun/Game.py, gemrb/GUIScripts/darksun/DSCharGenRules.py, tests/scenarios/chargen_rules.json]
tags: [chargen, rules]
generated:
  by: antigravity/gemini
  at: 2026-11-28T22:05:00Z
---

# Chargen tables, psionic SPLs and rules helper

## Goal
Result (2026-11-29): done. `tools/rules.py` now writes `ALIGNS.2DA`, `ALIGNMNT.2DA` (druids True Neutral only, per DSUN.EXE), and `AVPREFIX.2DA` (`avBase = 0` so `FillPlayerInfo` keeps the CRE animation without missing `avprefr.2da`); `tools/pregens.py` emits all 34 stub `DSPS139..172.SPL`, `DSPSION.2DA` (3 disciplines), and `DSBASE.CRE` (clean empty PC template, `IE_KIT = 0`); `DSCharGenRules.py` (hooked by `Game.py`) patches `GUICommon.IsDualClassed` to scan multi-class bits past 15 for `CLASS13` and implements pure-2DA chargen queries, DS1 stat rolling, validation, and `FinalizePC`. Scenario `chargen_rules` passes (11/11 expects); full suite 59/59 passed.

Provide the native GemRB 2DAs, stub psionic power SPLs, clean base CRE template, `GUICommon` psionicist bit-scan override, and pure-2DA chargen rules/finalizer module that all DS chargen screens build on.

## Context
- [DS chargen screens](/tasks/ds-chargen-ui.md)
- [Character rules](/gameplay/character-rules.md)
- [Port decisions](/decisions/port-decisions.md)

## Approach
- `tools/rules.py`: write `ALIGNS.2DA` (9 alignments with strrefs/usability) and `ALIGNMNT.2DA` (class alignment legality: druid = TN, ranger = LG/NG/CG, thief = non-LG, others = any; multi-class = intersection of members).
- `tools/pregens.py` (or `tools/rules.py`): emit all 34 DS1 stub psionic `DSPS139.SPL`..`DSPS172.SPL` (not only the subset used by pregens) and `DSPSION.2DA` (`SPL`, `NAME_REF`, `DISCIPLINE`, `DESC_REF` across Psychokinesis, Psychometabolism, Telepathy). Also write `DSBASE.CRE` (protagon template with ruby item stripped and `IE_KIT = 0`).
- `gemrb/GUIScripts/darksun/Game.py`: patch `GUICommon.IsDualClassed` (and check `IsMultiClassed`) so multi-class bit scans reach `CLASS13` (ID 22, bit 21) instead of stopping at bit 15.
- `gemrb/GUIScripts/darksun/DSCharGenRules.py`: pure-2DA queries (sex-filtered races via `races.2da` `SEXES`, race-legal classes/gladiator kit/multi-class combos, class-legal alignments, DS1 ability roll `best of 4 x (4d4+4) + racial mod`, starting XP/levels/HP/THAC0/saves, proficiency slots/caps, thief skill points, psionic power list) and `FinalizePC(slot, draft)` using `CreatePlayer("dsbase", ...)`, setting stats/portraits/name, proficiency stars via `ApplyEffect("Proficiency", ...)`, thief skills, `LearnSpell` for psionics, `ResolveClassAbilities` for gladiator, and `IE_KIT = 0` for kitless PCs.

## Done when
Scenario `chargen_rules` creates custom PCs (mul gladiator, thri-kreen psionicist, elf fighter/preserver/thief, human fighter/psionicist dual check) through `DSCharGenRules.FinalizePC`, checks `GUICommon.IsMultiClassed` / `IsDualClassed` past bit 15, and verifies all tables, stats, stars, skills, kit abilities, and psionics in-engine.

## Depends on
- [DS1 party creation (pregens)](/tasks/ds1-party-chargen.md).
