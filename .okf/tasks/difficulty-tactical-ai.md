---
type: task
title: 'Difficulty: smarter enemy tactics on Hard and Hideous'
description: 'Add difficulty-gated enemy combat behaviour: more tactical on Hard (focus wounded, keep casters back), much smarter and more careful on Hideous.'
status: draft
task_state: done
parent: difficulty-settings
priority: 5
size: L
depends_on: [/tasks/difficulty-settings.md]
touches: [tools/creatures.py, tests/scenarios/]
tags: [rules, combat, ai]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: smarter enemy tactics on Hard and Hideous

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (Hard = slider 3, `Difficulty(4)` in scripts; Hideous = slider 4, `Difficulty(5)`).

## Why
Part of the umbrella's Hard and Hideous levels. Enemies use the same combat script (`DSCOMBAT`) at every level.

## Do
- List the current `DSCOMBAT` behaviour ([creature spellcasting](/tasks/creature-spellcasting.md), [creature spell sets](/gameplay/creature-spell-sets.md)).
- Add blocks gated by `Difficulty(4)` / `Difficulty(5)`: e.g. target the weakest or a caster, retreat when badly hurt, casters keep their distance. The user picks the behaviours.
- Keep DS1's own behaviour at Easy and Balanced.

## Done when
Scenarios show the gated behaviour at Hard/Hideous and not at Balanced, and `bout_pacing` still passes.

## Findings (2026-12-11)
What enemies do now, at every level (`tools/dscombat.py` `baf`, which writes `gemrb/baf/DSCOMBAT.baf` and `gemrb/baf_ds2/DSCOMBAT.baf`):
- **Target**: always `NearestEnemyOf(Myself)`, for spells, psionics and the plain `Attack`. Nothing looks at HP, class or AC.
- **Spells**: once a round (LOCALS timer `DSCASTRD`) a caster rolls 1d<weight> for each castable spell (DS SpellWeights) and casts the highest roll. Touch spells roll only with an enemy in reach. Area spells roll only with none of the caster's side near the target. The cast is `SpellRES` at the nearest enemy, which walks into range. DS1's "step back before a cast" and per-spell range are not ported (header of `dscombat.py`).
- **Psionics (DS1)**: a monster with no set spell left draws one of its set's 10 powers a round and uses it at the nearest enemy if its DSPSP pool pays.
- **DS2 only**: heals a hurt ally or itself first (`heal_blocks`), fights only with the party in a fight or in sight (`PARTY_GATE`), and attacks faction foes (`faction_blocks`).
- **Fleeing**: only creatures whose record mind is 1 (`DSFLEE`, `RunAwayFrom`). Morale never breaks (every CRE morale 10, break 0; `ds-vs-gemrb.md` "Morale": neither DS1 nor BG2 makes monsters flee on morale). That is DS1's behaviour, kept at Easy and Balanced.
- **Difficulty gates exist**: every monster CRE has `DSDIFF` in its race slot (0x258, before DSCOMBAT), which already applies the to-hit by level (`tools/difficulty.py`). The new blocks can sit in DSCOMBAT itself, before its current blocks, gated by `Difficulty(4)` (Hard) or `DifficultyGT(3)` (Hard and Hideous) / `Difficulty(5)` (Hideous).
- **GemRB has the objects these need** (`core/GameScript/GameScript.cpp` object table): `WeakestOf`, `MostDamagedOf`, `WorstAC`, `FarthestEnemyOf`, `NearestEnemyOfType`, `StrongestOf`; triggers `HPPercentLT`, `Range`, `Class`; actions `RunAwayFrom`, `Attack`, `SpellRES`. Which creatures `WeakestOf`/`MostDamagedOf` choose from (the caller's own side or every creature in the area) must be checked in the 0.9.5 ship tree before use; the target filter can be `NearestEnemyOf`-based instead (`Nth`-nearest enemies plus `HPPercentLT`, as `heal_blocks` does for allies).

## Proposed menu (the user picks)
Each item names the GemRB route. "H" = Hard and Hideous, "X" = Hideous only (proposed split).
1. **Focus the wounded** (H): attack and cast at an enemy in sight below 50 % HP (nearest first of up to 5 nearest enemies, `HPPercentLT`) instead of the nearest. Falls back to the nearest.
2. **Go for casters** (X): melee monsters go for an enemy preserver/defiler/cleric/psionicist in sight (`Class` on the Nth nearest enemy) within a set range, so they don't cross the whole map past fighters.
3. **Casters keep their distance** (H): a creature with a castable spell and an enemy within 2 m steps back (`RunAwayFrom`, about 1 s) before its cast; this is DS1's own unported "step back before a cast", so on Hard it is arguably DS1 behaviour.
4. **Retreat when badly hurt** (X): below 25 % HP a creature with allies nearby runs away for a few seconds, once per fight (LOCALS flag), then fights again. DS1 has no such rule; this is new behaviour.
5. **Aim area spells** (X): area spells at the enemy with the most enemies near it (Nth-nearest checks), not just the nearest.
6. **Use the best spell, not a roll** (X): cast the highest-weight castable spell instead of the DS weighted roll.

## Questions for the user
1. Which of the six (or others) do you want, and at which level (Hard, Hideous, or both)? The split above is a proposal.
2. Retreat (4) is not DS1 behaviour at any level: OK as a Hideous-only addition, or leave it out?
3. Should the tactics apply to DS2 enemies too (its own DSCOMBAT), or DS1 only?
4. Is "focus the wounded" at under 50 % the right line, or another number?

## Answers (user, 2026-12-11)
1. All six, at the levels proposed: Hard and Hideous for 1 (focus the wounded) and 3 (casters keep their distance); Hideous only for 2, 4, 5, 6.
2. Retreat (4): Hideous only.
3. DS2 enemies get the tactics too (its own DSCOMBAT), not DS1 only.
4. "Focus the wounded" at under **35 %** HP (not 50 %).

Result: answered; the work is [difficulty-tactical-ai-build](/tasks/difficulty-tactical-ai-build.md) (promoted to open).
