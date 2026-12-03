---
type: task
title: 'Difficulty raises monster to-hit: build'
description: 'Build the user''s choice: a ToHitModifier SPL per non-Balanced level (-1 Easy, +1 Hard, +3 Hideous) applied or removed by a shared DSDIFF.BCS in every monster CRE, and a difflvls.2da DMG row of -10/0/+25/+50 %.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/difficulty-tohit-choice.md]
touches: [tools/actors.py, tools/build_game.py, tests/scenarios/difficulty_monster_tohit.json, gemrb/override/difflvls.2da]
tags: [rules, combat, creatures]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# Difficulty raises monster to-hit: build

## Goal
Monsters hit more often at harder difficulty, as the user chose in [difficulty-tohit-choice](/tasks/difficulty-tohit-choice.md).

**Result (2026-12-03):** built as `tools/difficulty.py` (one `LEVELS` table: SPLs, `DSDIFF` race-slot script in every monster CRE, `difflvls.2da`); scenario `difficulty_monster_tohit` shows -1/+1/+3 against Balanced both ways. The default slider is HARD, so see [difficulty-default-level](/tasks/difficulty-default-level.md).

## Context
- [Difficulty raises monster to-hit](/ideas/difficulty-monster-tohit.md): options, source evidence, option 4.
- [Monster proficiency by class and level](/tasks/monster-proficiency-levels.md): the Balanced THAC0 offset this stacks on.
- `tools/traps.py:36` `write_spl`: an existing SPL writer to copy.

## The user's values (2026-12-02, [idea](/ideas/difficulty-monster-tohit.md))
| DS level | Monster to-hit | Enemy damage (difflvls.2da DMG) |
|---|---|---|
| Easy | -1 | -10 % |
| Balanced | 0 | 0 % |
| Hard | +1 | +25 % |
| Hideous | +3 | +50 % |

The user may change these later: keep them in one table in the code. Easy has a malus, so there are three spells (-1, +1, +3), not two.

**Open point, the level mapping** (not the user's words, a proposal): GemRB has five columns and the port's default slider 2 is CORE. Proposed: EASY and NORMAL = Easy, CORE = Balanced, HARD = Hard, INSANE = Hideous, unless [Support difficulty settings](/tasks/difficulty-settings.md) has settled another mapping by then; use the same one for the DMG row and the script's `Difficulty` checks.

## Approach
1. Write SPLs with one opcode 54 (`ToHitModifier`) effect each, permanent until removed, values from the table above.
2. Write `DSDIFF.BCS`: per non-Balanced level (for Easy the test is the other way round: apply below Balanced, remove at Balanced and above), `DifficultyGT(n)` and a LOCALS flag unset -> `ApplySpellRES` + set flag; `DifficultyLT(n+1)` and flag set -> remove the bonus (check that 0.9.5 has `RemoveSpellRES`; else an SPL with opcode 321 removing by resource) + clear flag.
3. Put `DSDIFF` in a free script slot of every monster CRE in `tools/actors.py` (not PCs, not the narrator or sensor CREs).
4. Ship a `difflvls.2da` in the port's override with the DMG row from the table (the other rows as GemRB's shared table has them unless difficulty-settings changes them); check where the port's other override 2DAs come from and put it there.
5. Scenario: set `Difficulty Level`, spawn a monster, read its to-hit (or THAC0 shown in the harness actor dump) at Balanced and Hard, and after lowering it again.

## Done when
The scenario shows the monster's to-hit is -1 at Easy, +1 at Hard and +3 at Hideous against Balanced and follows a difficulty change both ways, the DMG row holds the user's percentages; all scenarios pass.

## Result (2026-12-03)
- `tools/difficulty.py`: `LEVELS` (GemRB level 1-5 -> DS level, to-hit, DMG %) is the one table; it writes `DSDIF0.SPL` (three opcode 321 effects removing the bonus SPLs), `DSDIFE/H/X.SPL` (opcode 54, -1/+1/+3, timing 9: kept in the effect queue and saved; timing 1 would change the base for good and 321 could not undo it), `DSDIFF.baf` and `difflvls.2da` (DMG -10/-10/0/+25/+50, other rows as GemRB's shared table) into Stage A's output. The proposed mapping is built (EASY, NORMAL = Easy; CORE = Balanced; HARD = Hard; INSANE = Hideous).
- `actors.py` puts `DSDIFF` in the race script slot (0x258, `make_cre(race_script=)`) of every creature it builds except the invisible helpers (door leaves, traps); narrators and PCs are built elsewhere. The script keeps LOCALS `DSDIFF` = bonus + 10 (0: none), one block per `Difficulty(n)`, and removes the bonus while the creature is `InParty`. `RemoveSpellRES` in GemRB only drops a known spell, hence the 321 SPL.
- Scenario `difficulty_monster_tohit` (D1RG1D, Chaero DS41): finds the actor's global id by script name (`GetPlayerName(id, 2)`), reads `GetCombatDetails` ToHitStats Generic at each slider value. GemRB keeps DS to-hit as THAC0, so the bonus lowers that value; the steps compare Balanced minus current. At D1RG04 a dialog opens at start and creature scripts wait for it, so the first try showed no change.
- FYI, not as the task assumed: the default slider is 3 (HARD), not 2, so a new game now gives monsters +1; and `Suppress Extra Difficulty Damage = 1` cancels the +25/+50 %. Filed [difficulty-default-level](/tasks/difficulty-default-level.md) (needs-user).

## Depends on
- [Difficulty and monster to-hit: user choice](/tasks/difficulty-tohit-choice.md)
