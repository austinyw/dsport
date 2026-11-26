---
type: task
title: 'DS1 hit points and Constitution'
description: 'DS1 has no additive per-level CON hit-point bonus; CON only sets a minimum level-up roll (rules block +0x38). GemRB uses the generic 2e hpconbon.2da from its shared override.'
status: draft
task_state: done
priority: 2
size: S
depends_on: [/tasks/ds-class-progression.md]
touches: [tools/rules.py]
tags: [chargen, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T18:00:00Z
---

# DS1 hit points and Constitution

## Goal
Write hpconbon.2da with DS1's rule: no additive CON bonus (warrior and other columns 0) and the exe's CON floor as MIN_ROLL (+1 for CON 0-19, +2 at 20, +3 at 21-22, +4 at 23-25; level-up HP = max(die roll, floor)). Check what the core reads from the other columns (Interface.cpp reads 5 columns into conmod; Actor HP adjustment) before zeroing them, and whether the GUIScripts' MinRoll use (LUCommon.SetupHP: only on Difficulty >= 3 without Maximum HP) matches the exe's always-rolled behaviour.

Result: rules.py writes hpconbon.2da (MIN_ROLL = exe floor, other columns 0; it replaces the demo's empty stub); rule_tables checks the values and a CON 18 fighter 9->10 gains +3 only. GemRB applies MIN_ROLL only at Difficulty >= 3 (kept, see character-rules).

## Context
[Character rules](/gameplay/character-rules.md); `ref/opends/docs/reference/rules-tables.md` section 1 (+0x38 CON-indexed HP floor). Found while doing [Class progression tables](/tasks/ds-class-progression.md): the run log shows `hpconbon.2da` found in GemRB's shared Override.

## Done when
`rule_tables` checks the hpconbon values and that a CON 18 fighter gains no flat CON hit points on a level-up.

## Depends on
- [Class progression tables](/tasks/ds-class-progression.md)
