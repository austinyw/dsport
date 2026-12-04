---
type: task
title: 'Difficulty: which level the game starts at, and the damage suppression'
description: 'The game starts at GemRB slider 3 (HARD = DS Hard: monsters +1 to-hit) and Suppress Extra Difficulty Damage cancels the +25/+50 % DMG values; the user picks the default level and whether the suppression goes.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/difficulty-monster-tohit-build.md]
touches: [tools/build_game.py, gemrb/GUIScripts/darksun/DSCharGenRules.py, tests/scenarios/difficulty_monster_tohit.json, tests/scenarios/bout_pacing.json]
tags: [rules, combat, difficulty]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Difficulty: which level the game starts at, and the damage suppression

## Goal
A new game starts at DS Balanced, and the user's enemy damage values for Hard and Hideous take effect.

## What [the build](/tasks/difficulty-monster-tohit-build.md) found (2026-12-03)
- The [idea](/ideas/difficulty-monster-tohit.md) says the port's default slider is 2 (CORE) "from chargen FinalizePC". No GUI script sets `Difficulty Level`, so GemRB's shared `defaults.ini` value **3** applies (see [Character rules](/gameplay/character-rules.md), "Difficulty"). With the proposed mapping in `tools/difficulty.py` (EASY, NORMAL = Easy; CORE = Balanced; HARD = Hard; INSANE = Hideous), **a new game now runs at DS Hard: monsters get +1 to-hit** (`DSDIFH`).
- `build_game.py` writes `Suppress Extra Difficulty Damage = 1` into `darksun.ini` (combat-pacing). GemRB then drops every positive DMG value (`Actor::Damage`: `!noExtraDifficultyDmg || adjustmentPercent < 0`), so the user's +25 % (Hard) and +50 % (Hideous) never apply; only Easy's -10 % does. The option also drops the XP row.
- Slider 3 was kept because a lower value changes PC HP rolls: `LUCommon.SetupHP` gives maximum HP below 3 (unless `Maximum HP`).

## Questions for the user
1. Which slider value does a new game start at? Options: (a) set `Difficulty Level = 2` (CORE = Balanced) in `darksun.ini` and make the port's HP rolls not depend on it (a DS `SetupHP` override); (b) keep slider 3 and move the mapping so HARD = Balanced (then only INSANE is above it: DS Hard and Hideous would share or one is lost); (c) keep it as built (default = DS Hard).
2. Drop `Suppress Extra Difficulty Damage = 1` so the DMG row works? With the build's table, slider 3 then gives +25 % instead of GemRB's +50 % that combat-pacing removed.

## User answers (2026-12-03)
1. **A new game starts at DS Balanced**: option (a), `Difficulty Level = 2` (CORE = Balanced) in `darksun.ini`, with a DS `SetupHP` override so PC HP rolls do not depend on the slider.
2. **Keep the damage values the user gave before** (+25 % enemy damage on Hard, +50 % on Hideous, -10 % on Easy, see the [idea](/ideas/difficulty-monster-tohit.md)): drop `Suppress Extra Difficulty Damage = 1` so the DMG row applies, and check that Balanced gets no extra damage and that the XP row is as the idea says.

## Approach (after the answer)
Change `darksun.ini` / `tools/difficulty.py` `LEVELS` as chosen; run `difficulty_monster_tohit`, `bout_pacing` and all scenarios.

## Done when
The user's answers are built and all scenarios pass.

## Result (2026-12-04)
`build_game.py` writes `Difficulty Level = 2` into `darksun.ini` instead of `Suppress Extra Difficulty Damage = 1`, so a new game starts at CORE = DS Balanced (DMG 0 %, XP row 0, no to-hit bonus) and Hard/Hideous get +25/+50 %. `DSCharGenRules.PatchSetupHP` wraps `LUCommon.SetupHP` (chargen and the shared level-up) to run as if at slider 3 when lower, so PC HP still rolls. `difficulty_monster_tohit` checks the default slider, the Suppress option off, and HP dice rolled at slider 2 (shared SetupHP: none); `bout_pacing` (damage cap 24) passes at Balanced. Follow-up: the shared spell-learning INT check has the same slider gate ([difficulty-spell-learn-int](/tasks/difficulty-spell-learn-int.md)).
