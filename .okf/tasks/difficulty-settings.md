---
type: task
title: 'Support difficulty settings'
description: 'Implement Easy, Balanced, Hard, and Hideous difficulty levels (hit/spell accuracy, enemy HP, non-magical wood/bone/obsidian weapon and leather armor degradation/breakage, smarter enemy AI, and original game audio cues on change).'
status: draft
task_state: done
priority: 7
size: L
depends_on: [/tasks/difficulty-tohit-options.md, /tasks/difficulty-tohit-choice.md]
touches: [gemrb/GUIScripts/darksun/DSOptions.py, gemrb/GUIScripts/darksun/DSPauseMenu.py, tests/scenarios/difficulty_options.json, tests/scenarios/options_display.json]
verify: [difficulty_options, options_display, difficulty_monster_tohit]
tags: [rules, combat, ui, audio]
generated:
  by: antigravity/gemini
  at: 2026-11-29T21:40:00Z
---

# Support difficulty settings

## Goal
Support four difficulty levels in-game, using native GemRB difficulty hooks where available and Dark Sun-flavoured mechanics and audio feedback:

- **Easy:** players hit (weapons and spells) more often; slightly lower enemy HP.
- **Balanced:** default.
- **Hard:** slight malus to player hitting; slightly higher enemy HP; non-magical wood, bone, and obsidian weapons and non-magical leather armor have a small chance to degrade, and enough degrades causes the item to break; enemies are more tactical.
- **Hideous:** everything in Hard, plus enemies are much smarter and more careful, and an additional small bonus to enemy HP.
- **Audio feedback:** play sounds from the original game when changing difficulty (e.g., `"Make way for the queen's garbage!"` when selecting Easy).

## Context
- Current state ([combat-pacing](/tasks/combat-pacing.md), 2026-12-01): no Dark Sun ini sets `Difficulty Level`, so GemRB's shared `defaults.ini` value 3 applies, which GemRB reads as **Hard** (slider 0-4 = Easy..Insane; `Difficulty(4)` in scripts; `difflvls.2da` DMG +50% for enemies). The build adds `Suppress Extra Difficulty Damage = 1` to `darksun.ini` so enemies deal 2e damage; level 3 is kept because lower levels change PC HP rolls (`LUCommon.SetupHP` gives maximum HP below 3). Revisit both when the levels are defined here.
- [Difficulty and monster to-hit: options](/tasks/difficulty-tohit-options.md) — research on how GemRB 0.9.5's `difflvls.2da`, `GameData::GetDifficultyMod`, and difficulty-gated script triggers/effects work.
- [Rules direction](/decisions/ds-vs-gemrb.md) — native engine features first; check `difflvls.2da` and item-breakage / on-hit / on-struck opcode support in GemRB before scripting custom logic.
- [Music and sound](/tasks/music-and-sound.md) — VOC-to-WAV audio pipeline for original game voice lines.

## Approach
1. Split into smaller tasks if needed when picked up (e.g., core `difflvls.2da` + HP/accuracy scaling, material degradation/breakage, tactical AI tiers, options UI + voice clips).
2. Wire difficulty selection in the options UI (`GUIOPT.py`) and play the corresponding original-game WAV line on change.
3. Implement hit/spell accuracy and enemy HP scaling via `difflvls.2da` and/or difficulty-gated effects per the findings of `difficulty-tohit-options`.
4. Tag non-magical wood/bone/obsidian weapons and non-magical leather armor in `tools/items.py` and add a Hard/Hideous degradation counter leading to breakage.
5. Add difficulty-gated tactical AI behaviours for Hard and Hideous enemies.

## Done when
Narrowed by the split below: this task is done when the options UI selects, applies and persists the four levels (scenario). The original list, now spread over the subtasks:
- Selecting each of the four difficulties in the options UI plays its original-game voice line and persists the setting.
- Harness scenarios verify hit/HP scaling across Easy/Balanced/Hard/Hideous, degradation/breakage of eligible non-magical gear on Hard+, and smarter enemy combat behaviour on Hard/Hideous.

## Split (2026-12-10)
Approach step 1: this task kept the level choice itself (options UI, applying and persisting it); the rest became proposed subtasks:
- [difficulty-voice-cues](/tasks/difficulty-voice-cues.md): the original-game line on each change (the user picks the clips).
- [difficulty-enemy-hp](/tasks/difficulty-enemy-hp.md): enemy max HP per level.
- [difficulty-player-accuracy](/tasks/difficulty-player-accuracy.md): party weapon and spell accuracy per level.
- [difficulty-gear-degradation](/tasks/difficulty-gear-degradation.md): wood/bone/obsidian weapons and leather armor wear and break on Hard+.
- [difficulty-tactical-ai](/tasks/difficulty-tactical-ai.md): smarter enemies on Hard and Hideous.
Monster to-hit and enemy damage per level were already done ([difficulty-monster-tohit-build](/tasks/difficulty-monster-tohit-build.md)). A DS1-styled options panel is [options-menu-ds-panel](/tasks/options-menu-ds-panel.md).

## Result (2026-12-10)
- The Esc menu's Options view has a fourth button, `<LEVEL> GAME` (`EASY`/`BALANCED`/`HARD`/`HIDEOUS GAME`): each press moves to the next level (wrapping) and the title shows `Difficulty: <level>`. `DSOptions.DIFFICULTIES` maps the DS levels to GemRB's slider: Easy 1, Balanced 2, Hard 3, Hideous 4 (`tools/difficulty.py` `LEVELS`: sliders 0 and 1 are both DS Easy; slider 0 shows as Easy).
- Applied at once: `GemRB.SetVar("Difficulty Level", n)` calls `UpdateActorConfig`, which re-reads the slider into the engine's difficulty (`GUIScript.cpp` SetVar, `Actor.cpp` UpdateActorConfig; the `Difficulty` trigger reads the variable directly, so `DSDIFF` follows too).
- Persisted in the cfg GemRB was started with (`DSOptions.WriteCfg`, as Fullscreen/Height), not by `GemRB.SaveConfig`: that writes `gem-darksun.ini` into the game folder (shared by every harness run), and once that file exists GemRB reads it instead of the build's `darksun.ini` (`Interface::Init`). A cfg key wins over the game ini at start (`Interface::InitializeVarsWithINI`: "GemRB.cfg has priority", it skips variables the cfg already set).
- "GAME: BALANCED" was too wide for the 156 px button and wrapped to "GAME:" (shot of the first run), hence `<LEVEL> GAME` (13 letters, fits: shots `options`, `hideous`).
- Scenario `difficulty_options` (proved: main's game FAIL "press failed", this build PASS): the run's cfg starts with `Difficulty Level=3`, the game starts on Hard although `darksun.ini` says 2; presses go Hideous (var 4, cfg 4), Easy (1), Balanced (2). `options_display` now expects `BALANCED GAME` on control 4.

## Depends on
- [Difficulty and monster to-hit: options](/tasks/difficulty-tohit-options.md)
