---
type: task
title: 'Difficulty: a fifth, easiest level "Story" (Hideous mirrored)'
description: 'GemRB has five difficulty levels and the port uses four (GemRB 1 and 2 are both Easy). Make GemRB level 1 a new Story level that mirrors Hideous in the other direction, in tools/difficulty.py, the Options slider, scripts and scenarios.'
status: draft
task_state: done
priority: 3
size: M
parent: difficulty-settings
depends_on: []
touches: [tools/difficulty.py, tests/scenarios/difficulty_enemy_hp.json, tests/scenarios/difficulty_player_accuracy.json, tests/scenarios/difficulty_monster_tohit.json, tests/scenarios/difficulty_options.json, gemrb/GUIScripts/darksun/DSOptions.py, gemrb/GUIScripts/darksun/DSOptionsPanel.py, .okf/gameplay/character-rules.md]
verify: [difficulty_options, difficulty_monster_tohit, difficulty_enemy_hp, difficulty_player_accuracy, bout_pacing]
tags: [difficulty, ds1, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Difficulty: a fifth, easiest level "Story"

## Why
User decision (2026-12-11): "since GemRB has 5 difficulty modes, we should add an easiest mode called Story, which is
basically a mirror of Hideous in the other direction."

Today `tools/difficulty.py` `LEVELS` maps GemRB 1 (EASY) and 2 (NORMAL) both to Easy; the Options view's slider has four
positions (`DSOptions.DIFFICULTIES`: Easy 1, Balanced 2, Hard 3, Hideous 4; scripts see `Difficulty(n+1)`).

## The level (Hideous mirrored around Balanced)
| | Story (new, GemRB 1) | Easy (GemRB 2) | Balanced | Hard | Hideous |
|---|---|---|---|---|---|
| Enemy to-hit | -3 | -1 | 0 | +1 | +3 |
| Enemy damage | -50 % | -10 % | 0 | +25 % | +50 % |
| Enemy max HP | -25 % | -10 % | 0 | +10 % | +25 % |
| Party to-hit | +1 | +1 | 0 | -1 | -1 |
| Enemy saves | -1 | -1 | 0 | +1 | +1 |
| Tactics (DSCOMBAT) | none | none | none | Hard set | Hideous set |
| Gear degradation | no | no | no | yes | yes |

Party to-hit and enemy saves mirror Hideous's -1/+1 exactly (+1/-1, the same as Easy). If the user wants Story to go
further there (e.g. party +2, enemy saves -2), that is a one-line change; ask when presenting the result.

## Do
- `LEVELS[1]` = Story with the values above; Story has its own monster to-hit (-3), so it gets its own SPL in `SPELLS`
  (e.g. `DSDIFS`: that level's to-hit, damage and HP effects); `difficulty.hp_percent` / `save_bonus` asserts still hold.
- Options view: five slider positions (Story, Easy, Balanced, Hard, Hideous) in both games; check the slider art has
  room, else a fifth label. Keep the default level (difficulty-default-level) as it is.
- Anything that reads the level by number: `DSPauseMenu.NextDifficulty`, scripts' `Difficulty(n)` gates (Hard = 4,
  Hideous = 5 do not move), the gear-degradation and spell-learning gates, the voice-cue task
  ([difficulty-voice-cues](/tasks/difficulty-voice-cues.md): Story needs a sound too).
- Scenarios: extend `difficulty_enemy_hp` and `difficulty_player_accuracy` with Story; check `bout_pacing` is unchanged.
- Update the level table in [character rules](/gameplay/character-rules.md).

## Done when
Story is pickable in both games' Options view, applies the values above (scenarios), and the other four levels behave as
before.

## Result
Result (2026-12-11): GemRB EASY (slider 0) is now Story: `tools/difficulty.py` LEVELS[1] = ('Story', -3, -50, -25, +1, -1) with its own SPL DSDIFS (to-hit -3, max HP 75 %, saves -1); difflvls DMG row -50/-10/0/25/50. The Options button (`DSOptions.DIFFICULTIES`, shared by DS1 and DS2) cycles Story -> Easy -> Balanced -> Hard -> Hideous (a text button, no slider art to fit). Gates by number are unchanged (DSCOMBAT `Difficulty(5)`/`DifficultyGT(3)`, DSWeaponBreak slider >= 3). Scenarios pass: difficulty_options (Hideous -> STORY, cfg 0), difficulty_monster_tohit (Story -3), difficulty_enemy_hp (Chaero 22/22 at Story, 19/27 after Story -> Easy), difficulty_player_accuracy (Story +1/-1), bout_pacing unchanged. Open for the user: party to-hit/enemy saves at Story equal Easy (+1/-1) as the task proposed; going further (e.g. +2/-2) is a one-line LEVELS change. Story's level-change sound is in difficulty-voice-cues.
