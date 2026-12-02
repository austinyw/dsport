---
type: task
title: 'Support difficulty settings'
description: 'Implement Easy, Balanced, Hard, and Hideous difficulty levels (hit/spell accuracy, enemy HP, non-magical wood/bone/obsidian weapon and leather armor degradation/breakage, smarter enemy AI, and original game audio cues on change).'
status: draft
task_state: open
priority: 7
size: L
depends_on: [/tasks/difficulty-tohit-options.md, /tasks/difficulty-tohit-choice.md]
touches: [gemrb/override/difflvls.2da, gemrb/GUIScripts/darksun/GUIOPT.py, tools/items.py, tools/creatures.py, tools/build_game.py]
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
- Selecting each of the four difficulties in the options UI plays its original-game voice line and persists the setting.
- Harness scenarios verify hit/HP scaling across Easy/Balanced/Hard/Hideous, degradation/breakage of eligible non-magical gear on Hard+, and smarter enemy combat behaviour on Hard/Hideous.

## Depends on
- [Difficulty and monster to-hit: options](/tasks/difficulty-tohit-options.md)
