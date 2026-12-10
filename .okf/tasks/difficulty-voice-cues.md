---
type: task
title: 'Difficulty: original-game voice line on each level change'
description: 'Play a short original DS1/DS2 sound or speech line when the player picks Easy, Balanced, Hard or Hideous in the Options view.'
status: draft
task_state: proposed
parent: difficulty-settings
priority: 6
size: S
depends_on: [/tasks/difficulty-settings.md]
touches: [gemrb/GUIScripts/darksun/DSPauseMenu.py, tools/build_game.py]
tags: [ui, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T13:00:00Z
---

# Difficulty: original-game voice line on each level change

Split out of [difficulty-settings](/tasks/difficulty-settings.md) (2026-12-10). The level is picked in the Esc menu's Options view (`DSOptions.DIFFICULTIES`: Easy = slider 1, Balanced 2, Hard 3, Hideous 4), applied at once and kept in the cfg.

## Why
The umbrella task asks for audio feedback on a difficulty change (its example: "Make way for the queen's garbage!" for Easy). Nothing plays today.

## Do
- Find candidate clips: DS1's `BVOC` sounds are effects of at most 3 s (no speech, [character rules](/gameplay/character-rules.md)); DS2's `SPCHn.VOC` are narration lines. Look for the quoted line and three more fitting lines. **The user picks the four clips**: list candidates with file names and lengths, then set needs-user.
- Convert them through the existing VOC-to-WAV pipeline ([music-and-sound](/tasks/music-and-sound.md)) and play the level's clip from `DSPauseMenu.NextDifficulty` (`GemRB.PlaySound`).

## Done when
Each level plays its chosen clip on change; a scenario with `"audio": true` checks the clip is played.
