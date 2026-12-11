---
type: task
title: 'DS1: Hold Undead holds undead only'
description: 'DSSP032 Hold Undead holds any creature: the port does not mark undead CREs. DS1 holds undead only (record flags 0x4200).'
status: draft
task_state: done
parent: ds1-scroll-spells-spl
priority: 5
size: S
touches: [tools/spells.py, tools/actors.py]
tags: [rules, spells]
verify: [hold_undead_undead_only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1: Hold Undead holds undead only

## Context
[ds1-scroll-spells-spl](/tasks/ds1-scroll-spells-spl.md) gave Hold Undead (SPIN 32) opcode 175 hold for 2+L rounds on any creature. DS1's power record has flags 0x4200 (yuan-ti `SpellRules.Default.cs` row 32), which limit it to undead; the port's CREs carry no undead mark (no `general.ids`, GENERAL byte unset), so the effect cannot be restricted yet.

## Approach
1. Find how DS1 decides "undead" (monster record race/flag; yuan-ti `SpellFlags` and the target filter for 0x4200).
2. Write it into the monster CREs (GENERAL 4 = UNDEAD, plus a `general.ids`) and give the hold opcode 175 param1 4 / param2 3 (GENERAL), or an opcode 318/324 immunity for the others.

## Done when
Hold Undead holds an undead monster and leaves a living one free (a scenario shows both).

## Result
DS1 decides "undead" by race 9 (`Combatant.IsUndead`), and the target filter `80F5:1CF7` (yuan-ti `SpellRules.TargetFilters`: effects 32 and 191, undead only) is what limits Hold Undead; its flags 0x4200 are not mind (0x26), so the undead's mind immunity does not stop it. The port: `actors.cre_general` writes CRE GENERAL (0x271) = 4 UNDEAD for race-9 records (`ie/formats.make_cre` `general=`); DSSP032 holds with opcode 185 State:Hold2 (same `fx_hold_creature` as 175) with param2 3 GENERAL / param1 4 (`EffectQueue::match_ids` compares the stat; no `general.ids` needed). Not 175: `ds1_defenses` gives every undead opcode 101 immunity to 175, so the old SPL held anything except undead. `spells.py --selftest` checks the effect; scenario `hold_undead_undead_only`: a Shadow (D1C00153) is held, a Djinn (D1C00122) is not (both at save vs spell 25, the stat maximum: 40 is clamped to 25). `harness.py --prove`: main's game FAIL 6/10 (Shadow not GENERAL UNDEAD, not held; Djinn held), this build PASS 10/10. The 70 `GUIScript/ERROR: Runtime Error` lines come with `DSHarness.SpeakerID` + `SetPlayerStat` on a non-party actor; `monster_stats_ds1` on this build shows the same 70.
