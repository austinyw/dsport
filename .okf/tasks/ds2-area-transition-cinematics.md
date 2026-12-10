---
type: task
title: 'DS2 mid-game FLI cinematics: 2.FLI-4.FLI (REQUEST 6) with CD tracks 38-40'
description: 'Play DS2''s mid-game movies 2.FLI-4.FLI with their CD audio tracks 38-40 where REQUEST 6 asks for them (GPL200, GPL124, GPL1); unblocks ds2-ending-cinematic. User choice 2026-12-07 (was: area transition progression cinematics).'
status: draft
task_state: in-progress
verify_none: 'converted to needs-user: original Nov 29 premise conflicts with Dec 1-3 decisions (area-change-load-screen, ds2-intro-bit-flags) and ds2-ending-cinematic expects this task to build 2.FLI-4.FLI playback'
priority: 7
size: M
depends_on: [/tasks/ds2-region-entry-speech.md, /tasks/area-transition-screens.md]
touches: [tools/cinematics.py, tools/build_game.py, tools/rgn2area.py, gemrb/GUIScripts/darksun/TextScreen.py]
tags: [ds2, cinematics, audio, areas]
generated:
  by: antigravity/gemini
  at: 2026-11-29T21:40:00Z
---

# DS2 area transition progression cinematics

## Goal
In Dark Sun 2, replace the repeated area-transition voicelines and static transition image with small cinematics that play only once at specific story/progression intervals instead of firing constantly on every area transition.

## Context
- [DS2 region entry speech](/tasks/ds2-region-entry-speech.md) — converts DS2 `SPCHnn.VOC` lines to WAV and plays them on region entry.
- [Area transition screens](/tasks/area-transition-screens.md) and [Area transition screens (engine notes)](/engine/area-transition-screens.md) — how region transition art and audio work in DS1/DS2.
- [Cinematics (REQUEST 6)](/tasks/cinematic-requests.md) — existing `TextScreen` cinematic presentation in `gemrb/GUIScripts/darksun/TextScreen.py`.
- [Phase 5: Dark Sun 2](/tasks/phase-5-ds2.md).

## Approach
1. Map each DS2 area-transition voiceline + static image to the story/progression milestone where it belongs.
2. Present them as short cinematics (e.g., via `TextScreen` with synced audio and image, dismissible on click/Esc/Enter) gated by one-shot progression globals so each plays once when the player reaches that milestone rather than on every region transition.
3. Suppress the constant per-transition repeat once the milestone cinematic has been shown.

## Done when
- A DS2 scenario verifies that crossing a progression interval triggers the short area-transition cinematic (image + voiceline) once, and subsequent transitions through the same area do not replay it.

## Depends on
- [DS2 region entry speech](/tasks/ds2-region-entry-speech.md)
- [Area transition screens](/tasks/area-transition-screens.md)

## Answer (user, 2026-12-07)
**Option 1: this task now covers the mid-game FLI cinematics** `2.FLI`-`4.FLI` (`REQUEST 6`) with CD tracks 38-40, which unblocks [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md). `INTRn` stays non-blocking and the load screen stays first-load-only, as already decided.

## Question for the user (2026-12-06, answered above)
This task was filed on 2026-11-29 before `DSUN.EXE` was decoded, assuming DS2 repeated a static transition image and voicelines on every area transition. Since then (Dec 1–3):
- **Static transition image (`BMP 11004` + `PAL 1002`)**: built in `LoadScreen.py` ([area-load-picture](/tasks/area-load-picture.md)), and in [area-change-load-screen](/tasks/area-change-load-screen.md) you chose **first load only** (not on area changes).
- **Area-transition voicelines (`REQUEST 39`, `INTR1`–`INTR41`)**: all 36 sites are already translated (`PlaySoundNotRanged`, non-blocking over the new region) and DS2's own first-visit flags (`gnum[23]` bits, `gflag[83/84/280]`, etc.) already gate the story lines so repeat transitions play ~1 s filler (`INTR39`–`INTR41`) instead ([ds2-build-intr-speech](/tasks/ds2-build-intr-speech.md), [ds2-intro-bit-flags](/tasks/ds2-intro-bit-flags.md); tested by `ds2_intr_speech` and `ds2_intr_first_visit`).
- **Mid-game FLI cinematics (`REQUEST 6`: `2.FLI`–`4.FLI` + CD tracks 38–40)**: still unimplemented (3 TODOs in DS2: `GPL200@0x1111`, `GPL124@0x09f2`, `GPL1@0x02f8`), and [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md) (`5.FLI` + track 41) depends on this task assuming it builds FLI+audio playback.
- **Lord Warrior text pages (`BMP 11101`–`11138`)**: DS2's no-CD fallback for `INTR1`–`INTR38` (`11100 + n`), tracked separately in [ds2-lord-warrior-pages](/tasks/ds2-lord-warrior-pages.md).

How should we proceed?
1. **Repurpose this task for `2.FLI`–`4.FLI` (`REQUEST 6`)** with CD tracks 38–40 (unblocking [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md)), keeping `INTRn` non-blocking and `LoadScreen` first-load-only as already decided.
2. **Wrap `INTR1`–`INTR38` into dismissible `TextScreen` cinematics** (image/text page + `INTRn` audio, gated one-shot, suppressing `INTR39`–`INTR41` repeats; updating `ds2_intr_speech`/`ds2_intr_first_visit`) and split `2.FLI`–`4.FLI` into a separate task.
3. **Close this task as superseded** by [area-change-load-screen](/tasks/area-change-load-screen.md) and [ds2-intro-bit-flags](/tasks/ds2-intro-bit-flags.md), and split `2.FLI`–`4.FLI` into a separate task (repointing [ds2-ending-cinematic](/tasks/ds2-ending-cinematic.md)).
