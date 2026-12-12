---
type: task
title: 'Difficulty: original-game voice line on each level change'
description: 'Play a short original DS1/DS2 sound or speech line when the player picks Easy, Balanced, Hard or Hideous in the Options view.'
status: draft
task_state: done
parent: difficulty-settings
priority: 6
size: S
depends_on: [/tasks/difficulty-settings.md]
touches: [gemrb/GUIScripts/darksun/DSOptions.py, tests/scenarios/difficulty_sounds.json, tests/scenarios/ds2_difficulty_sounds.json]
verify: [difficulty_sounds, ds2_difficulty_sounds]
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

## Candidates (2026-12-11)
How they were found: every DS2 script call `REQUEST(44, …, n, 0)` (play `SPCHn.VOC`) was matched to the `PRINT_STRING` text printed within 4 lines of it (`extract/ds2/gpl/*.gpl`), and lengths read from `extract/ds2/sound/spchN.wav`. The text is the on-screen subtitle next to the call, so it is very likely, but not certainly, what the clip says (the user listened to SPCH50+ on 2026-12-01; see [area transition screens](/engine/area-transition-screens.md)).
- **The quoted line is in neither game**: no DS1 or DS2 text (`extract/` grep, `queen's garbage` / `make way for`) has it; the only hit is DS2 gpl270 "Grumbling, the miners agree to make way for you." (text only, no clip). DS1 has no speech at all: its `BVOC` are effects of at most 3 s.
- Shortlist (file, length, subtitle):

| Level | Clip | Length | Subtitle |
|---|---|---|---|
| Easy | `SPCH157.VOC` | 3.0 s | "These taverns are a fine place to rest on a hot day." |
| Easy | `SPCH119.VOC` | 3.7 s | "You are peons." (El) |
| Easy | `SPCH155.VOC` | 1.2 s | "Good day to you." |
| Balanced | `SPCH164.VOC` | 2.7 s | "Keep moving. Nothing of interest here." |
| Balanced | `SPCH162.VOC` | 1.5 s | "This is not my affair." |
| Balanced | `SPCH140.VOC` | 1.8 s | "Quiet, somebody's coming!" |
| Hard | `SPCH205.VOC` | 1.9 s | "Kill the drakes quickly!" |
| Hard | `SPCH123.VOC` | 7.2 s | "I will destroy you as I destroyed the others!" (El) |
| Hard | `SPCH80.VOC` | 5.2 s | "You're prophecies are meaningless, old toad!" |
| Hideous | `SPCH122.VOC` | 8.0 s | "Hurt you? I will kill you! Kill you all!" (El) |
| Hideous | `SPCH120.VOC` | 8.0 s | "I am the great El. Kneel before me and beg for mercy." |
| Hideous | `SPCH101.VOC` | 4.3 s | "Noooo! Not again!" |

- Other short lines (under 4 s): 138 "Where is that good-for-nothing Jann?" 2.2 s, 143 "What took you so long?" 2.2 s, 144 "I thought I saw something." 1.5 s, 145 "Guards? Alliance?" 1.9 s, 159 "Leave me be!" 1.4 s, 160 "I'm an innocent traveller! Leave me alone!" 3.6 s, 204 "They'll hear us any minute!" 3.6 s, 206 "The baby will cry soon; please kill the drakes!" 3.4 s.
- Listen with the converted files in `D:\Downloads\gemrb\dsport\extract\ds2\sound\spchN.wav`.

## User answer (2026-12-11)
The original games already play a sound when the difficulty changes; the port should play the same ones.
- **DS2** plays four: "Make way for the Queen's Garbage", a shriek, someone saying "Die!", and an angry yell (user, from
  the game). The search above only matched `PRINT_STRING` subtitles next to `SPCHn` calls, so it missed them: they are
  not subtitled script speech. Find where DS2's options/difficulty code picks the sound (DS2.EXE, the sound IDs it plays
  per level, and which file or bank holds them), then convert those.
- **DS1** plays spell-effect sounds (user; which ones is unknown): trace the same code in DS1's executable for the
  `BVOC` IDs per level. So each game uses its own sounds; no DS2 file is needed for DS1.
- A fifth level, Story ([difficulty-story-mode](/tasks/difficulty-story-mode.md)), is being added; the originals have four
  levels, so propose what Story plays (e.g. Easy's sound) and ask.

The shortlist above is obsolete unless the trace finds nothing.

## Result (2026-12-12)
Traced in both executables: the options panel's GAME DIFFICULTY handler plays `BVOC table[level]` (Easy..Hideous) when sound and sound effects are on. The table is the four DGROUP words right after the EASY/BALANCED/HARD/HIDEOUS name pointers.
- **DS2** (`E:\games\Dark Sun 2\DSUN.EXE`): words `cd 00 8f 00 e7 00 18 00` at file 0x4F6C9 (DGROUP 0x26C9) = BVOC **205, 143, 231, 24**; code at file 0x8b6b2: `cmp [0x13f7],0 / cmp [0x1435],0 / mov al,[0x26b5]; push ax; mov bx,[0x143a]; shl bx,1; push [bx+0x26c9]; call far 0x220:0x97`. Lengths 1.79 s, 0.31 s, 0.77 s, 2.21 s: matches the user's "Make way for the Queen's Garbage", shriek, "Die!", angry yell.
- **DS1** (`E:\games\Dark Sun\DSUN.EXE`): words `4f 00 4c 00 4b 00 09 00` at file 0x4ACA1 (DGROUP 0x2341) = BVOC **79, 76, 75, 9** (0.69, 2.14, 2.22, 1.95 s); code at file 0x7f866: `mov al,[0x232f]; push ax; mov bx,[0x11ae]; shl bx,1; mov al,[bx+0x2341]; push ax; call far 0x1f8:0xb5`.
- The build already writes every BVOC as `D1S<nnn>` / `D2S<nnn>` (`music.sound_effects`), so no build change. `DSOptions.DIFFICULTY_SOUNDS` + `DifficultySound(index)` pick the game by the first prefix present; `NextDifficulty` plays it with `GemRB.PlaySound` (GUI channel). Story (no original level) plays Easy's sound for now: the user's question is filed as [difficulty-story-sound](/tasks/difficulty-story-sound.md).
- Scenarios `difficulty_sounds` (DS1) and `ds2_difficulty_sounds` (DS2), `"audio": true`: press the difficulty row five times from Hard and check the recorded resrefs (PlaySound is wrapped, still plays) are Hideous, Story, Easy, Balanced, Hard's sounds and exist as WAVs.
