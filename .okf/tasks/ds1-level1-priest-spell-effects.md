---
type: task
title: 'DS1: give Invisibility to Undead, Protection from Evil and Shillelagh their effects'
description: 'Cilla''s cleric book has three level-1 spells written as castable stubs (spells.NONE). Port their DS conditions (24, 38) and the conjured club.'
status: draft
task_state: done
parent: ds1-default-party-powers-spells
priority: 7
size: M
depends_on: []
touches: [tools/spells.py, tools/actors.py]
tags: [ds1, spells, fidelity]
verify: [ds1_level1_priest_effects, hold_undead_undead_only, ds1_hold_person_persons_only, ds1_race12_persons, ds1_default_party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1: three level-1 priest spells with no effect

**Opened (agent, 2026-12-10):** follow-up of [ds1-default-party-powers-spells](/tasks/ds1-default-party-powers-spells.md). DS1's default party (Cilla) knows every level-1 priest spell, so `spells.SPELLS` now writes all of them; three are `NONE` (castable, nothing happens) because their DS effect has no port:
- Invisibility to Undead 75 (catalogue eff 24): needs undead told apart (Hold Undead 32 has the same gap).
- Protection from Evil 77 (eff 38, 3 rounds a level): DS condition 38, find what DSUN.EXE's combat rules give it (AC/saves vs evil?).
- Shillelagh 80 (4 rounds + 1 a level, self): a conjured or enchanted staff/club.
Also check the 2e-reading picks made there against DSUN.EXE: Shield 10 (set AC 4 for 5 rounds a level; DS eff 46), Curse 71 (-1 to hit and saves, no save, area 200 hitting everyone), Remove Fear 78 (ends panic), Magical Stone 76 (1d4 magic).

## Done when
Each of the three has its DS effect (or a documented reason it cannot), checked in a scenario.

## Result
Done 2026-12-12. DSUN.EXE condition handlers (yuan-ti `dsun-exe-reference.md`): Invisibility to Undead 75 = opcode 100 Protection:Creature GENERAL 4 UNDEAD (6 rounds); Protection from Evil 77 = opcode 219 against LE/NE/CE (3 rounds a level, GemRB's +2 AC and saves); Shillelagh 80 = opcode 111 club DI30024 for 4 + L rounds. Curse 71 is now -1 to hit only (DS1's Cursed has no save penalty, `80F5:119C`), Magical Stone 76 crushing; Shield 10 and Remove Fear 78 agree. `actors.cre_general` writes GENERAL 255 MONSTER for other monsters (GemRB matches a GENERAL of 0 against anything in opcode 100). `harness.py --prove ds1_level1_priest_effects`: main's game FAIL 4/6, this build PASS 6/6; hold_undead_undead_only 10/10, ds1_default_party 14/14, ds1_race12_persons 9/9, ds1_hold_person_persons_only 8/8 (its Curse step now counts the to-hit effect) PASS. Follow-up: ds2-level1-priest-spell-effects (proposed).
