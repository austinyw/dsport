---
type: task
title: 'Female PC voice: add a free female voice set'
description: 'Women PCs have no voice set because neither DS game nor the GemRB demo has one. User decision: add a free female set (licence that fits the port) and map IE_SEX 2 to it in PC_VOICES.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [pc-voice-sets.md]
touches: [gemrb/GUIScripts/darksun/DSCharGenRules.py]
tags: [chargen, audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T15:35:00Z
---

# Female PC voice

## Goal
Women PCs sound as the user wants: silent, or a female placeholder set.

## Context
- [pc-voice-sets](/tasks/pc-voice-sets.md) picks the voice set by `IE_SEX` through `DSCharGenRules.PC_VOICES` (`{1: "male001"}`); women get none.
- Neither original ships PC barks: DS1's 111 `BVOC` (`extract/ds1/sound/bvoc*.wav`) are sound effects of 0.05-3 s; DS2's 117 `SPCHn.VOC` are narration for the loading screens ([area-transition-screens](/engine/area-transition-screens.md)).
- The GemRB demo ships only `male001` (`demo/sounds/male001*.ogg`).

## Answer (user, 2026-12-04)
(c): add a free female set. Find one whose licence fits the port (CC0 / CC-BY or similar, credited as the licence asks), add it to the build and add a `2: "<set>"` entry; men keep `male001`. If no suitable set turns up, make it `needs-user` again with the candidates found.

## Candidates found (worker, 2026-12-04)
- **Female RPG Voice Starter Pack** by Cici Fyre, **CC0** (best fit). Three female voices (cute, medium, mature), 30 clips each (90 files, zip about 8.5 MB). It has attack 1-3, damaged 1-3, healed 1-3, jump 1-3 and spell lines; no clear death or select/acknowledge lines. Pages: https://opengameart.org/content/female-rpg-voice-starter-pack and https://cicifyre.itch.io/rpg-voice-starter-pack (free, pay what you want).
- **Dying Voices - Female - RPG** by Galacti-Chron on OpenGameArt: 54 female death sounds, listed as CC0 and CC-BY 3.0 (check its licence file). Could fill the death slot.
- **Female Gruntwork 1** on OpenGameArt (https://opengameart.org/content/female-gruntwork-1): hurt and fight grunts, **CC-BY 4.0** (needs a credit line).
- Cici Fyre's other free itch.io packs, "Free Voice Clips Pack (Mature Female)" and "(Bright Female)": licence not checked.

**Blocked:** OpenGameArt and itch.io answer this worker with HTTP 403 (WebFetch), and the auto-mode classifier denied downloading with curl. I could not get the files, read the licence file or listen to the clips.

## Open questions (2026-12-04)
1. Please download the Cici Fyre starter pack zip (CC0) and put it in the main checkout's `extract/voices/` (or name another folder). Optionally add the Dying Voices zip too.
2. Which of the three voices should women get: cute, medium or mature? Or should the follow-up add more than one female set?
3. Should the build convert the files from a zip you keep locally (like the GOG data), or should the zip go into the repo? The licence is CC0, so either works.

The follow-up [pc-voice-female-import](/tasks/pc-voice-female-import.md) does the conversion and the `2: "<set>"` entry once the files are in place.

## Earlier open questions (user, answered above)
1. Which do you want: (a) women silent, men keep the demo `male001` (current); (b) all PCs silent, as in DS1 (drop `male001` too); (c) a free female set added to the build (from where? it needs a license that fits the port)?
2. Optional ear check: do any DS1 `BVOC` sounds (in `extract/ds1/sound/`) sound like a PC grunt, scream or shout that could stand in for a voice slot (e.g. dying, hurt)?

## Approach
After the answer: (a) nothing to do; (b) empty `PC_VOICES` and update scenarios `pc_voice_sets` / `chargen_rules`; (c) add the set to the build and a `2: "<set>"` entry.

## Done when
`PC_VOICES` holds the user's choice and `pc_voice_sets` checks it.

## Depends on
- [pc-voice-sets](/tasks/pc-voice-sets.md)

## Answers (user, 2026-12-04)
1. The pack is downloaded: Cici Fyre's "RPG Voice Starter Pack" from https://opengameart.org/content/female-rpg-voice-starter-pack (OpenGameArt lists it CC0 only; the readme adds no terms, it only asks to see what people make). File: main checkout `extract/voices/RPG Voice Starter Pack.zip` (8.8 MB, 95 entries: `readme.txt`, `Type 1/`, `Type 2/`, `Type 3/`, 30 `.wav` each: attack1-3, damaged1-3, healed1-3, jump1-3 and spell names). `extract/` is git-ignored.
2. **Use all three voices as options for now** (user): three female sets, not one.
3. CC0 allows redistribution (copy, modify, bundle, also commercially, no attribution required), so the converted files may ship in the build; the zip itself stays local in `extract/voices/` like the other source data. Credit Cici Fyre in the build notes anyway.
The work is [pc-voice-female-import](/tasks/pc-voice-female-import.md), now open.
