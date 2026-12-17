---
type: task
title: 'DS2: effects for the party books'' level 2-4 priest stubs'
description: 'ds2-default-party-priest-books-higher gave Terrannus and Thy''rokh their captured level 2-4 priest books, but 22 of the new DS2 SPLs are castable stubs (spells.NONE): summons, conjured weapons, terrain and DS-only conditions.'
status: draft
task_state: open
verify: [ds2_priest_level2_4_party, ds2_priest_level2_4_foes]
parent: ds2-default-party-priest-books-higher
priority: 6
size: L
depends_on: []
touches: [tools/spells.py, tests/scenarios]
tags: [ds2, spells, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: effects for the party books' level 2-4 priest stubs

**Opened (agent, 2026-12-12):** follow-up of [ds2-default-party-priest-books-higher](/tasks/ds2-default-party-priest-books-higher.md).

`spells.DS2_SPELLS` now holds every spell of the default party's captured priest books. These still do nothing when cast (`NONE`): 128 Aid, 129 Altruism, 133 Dustdevil, 134 Find Traps, 135 Flame Blade, 136 Hesitation, 138 Music of the Spheres, 142 Spiritual Hammer, 145 Bramblestaff, 153 Magic Vestment, 154 Negative Plane Protection, 155 Plant Growth, 156 Prayer, 158 Remove Curse, 160 Remove Paralysis, 161 Sand Spray, 162 Spike Growth, 163 Stone Shape, 164 Strength of One, 165 Summon Insects, 174 Dust Cloud, 187 Return to Earth. Some ported ones are guesses from 2e rather than traced in DS2.EXE: 130 Barkskin (AC 6), 139/140/157 Resist Fire/Cold and Protection from Fire (50% resistance), 146 Create Smoke (Blind 4 rounds), 170 Condense (3d6 magic).

## Do
- Per spell, read the DS2 power record (catalogue `eff`, dice, area, target) and DS2.EXE's handling of its condition code, then port it the way the level-1 spells were (DS1 namesake where one exists, an opcode, a summon or a conjured weapon).
- A scenario that casts a sample per kind (buff, condition, summon) and checks the effect.

## Justification
The first DS2 party's priests cast these from the first fight; a stub spends the cast and does nothing.

## Result
Done 2026-12-17. All 22 stubs have an effect (`spells.DS2_SPELLS`; only Wall of Fog 12 is still `NONE`). Read in DS2.EXE's handlers (ovr10, switch key = SPIN id - 1) or condition code: Aid, Altruism, Barkskin, Magic Vestment, Hesitation, Music of the Spheres, Prayer, Remove Paralysis, Stone Shape, Strength of One, Spike Growth's movement, the three conjured weapons. From the record or the spell text, because no handler was found: Find Traps, Negative Plane Protection, Sand Spray, Spike Growth's 2d4, Summon Insects, Dust Cloud, Return to the Earth, Dustdevil, Plant Growth (its tenth of the speed is 2e's); Remove Curse ends Cursed as its text says, while the exe only restores Strength. The guesses: Barkskin was wrong (AC 6 - level / 4, saves +1); half damage from fire and cold is the spell texts'; Create Smoke's Blind is the record's and it now has its area 120; Condense does crushing damage (the record's bludgeoning bit).

Not ported: the +3 saves against fire and cold, Dust Cloud stopping missiles, Summon Insects' AC and to-hit penalties and its damage each round (text only).

Found on the way: GemRB fires melee hits with projectl.ids value 78, and the new areas pushed an area projectile onto it, so one hit hurt the whole party. `spells.pro_value` now skips 78 (selftest, pitfalls.md, the foes scenario's last check).

Scenarios `ds2_priest_level2_4_party` and `ds2_priest_level2_4_foes`; details in "DS2 level 2-4 priest spells", `.okf/gameplay/creature-spell-sets.md`. Follow-up: [ds2-cursed-slowed-penalties](/tasks/ds2-cursed-slowed-penalties.md).

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED conflict .okf/project/pitfalls.md ds2-level2-4-priest-spell-effects: merge conflict in .okf/project/pitfalls.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/project/pitfalls.md CONFLICT (content): Merge conflict in .okf/project/pitfalls.md Auto-merging tools/build_game.py Automatic merge failed; fix conflicts and then commit the result.

Resolved 2026-12-17: merged main, kept both pitfalls entries.

### Finish refusal 2 (2026-12-17)

Reason: REFUSED conflict .okf/project/pitfalls.md REFUSED conflict .okf/tasks/index.md ds2-level2-4-priest-spell-effects: merge conflict in .okf/project/pitfalls.md, .okf/tasks/index.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/project/pitfalls.md CONFLICT (content): Merge conflict in .okf/project/pitfalls.md Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Automatic merge failed; fix conflicts and then commit the result.

Resolved 2026-12-17: merged main at c8f86679. The clash was only line endings beside this task's new pitfalls entry; both sides kept. Still to do: rebuild (main changed `tools/translate`), gate, finish.
