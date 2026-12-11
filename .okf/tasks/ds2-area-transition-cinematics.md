---
type: task
title: 'DS2 mid-game FLI cinematics: 2.FLI-4.FLI (REQUEST 6) with CD tracks 38-40'
description: 'Play DS2''s mid-game movies 2.FLI-4.FLI with their CD audio tracks 38-40 where REQUEST 6 asks for them (GPL200, GPL124, GPL1); unblocks ds2-ending-cinematic. User choice 2026-12-07 (was: area transition progression cinematics).'
status: draft
task_state: done
verify: [ds2_fli_movie]
priority: 7
size: M
depends_on: [/tasks/ds2-region-entry-speech.md, /tasks/area-transition-screens.md]
touches: [tools/fli2mve.py, tools/build_ds2.py, tools/build_game.py, tools/translate/actions.py, tests/scenarios/ds2_fli_movie.json]
tags: [ds2, cinematics, audio, areas]
generated:
  by: antigravity/gemini
  at: 2026-11-29T21:40:00Z
---

# DS2 mid-game FLI cinematics (2.FLI-4.FLI)

## Goal (since 2026-12-07)
Play `2.FLI`-`4.FLI` with CD tracks 38-40 where GPL `REQUEST(6, who, n)` asks for them (GPL 200 @0x1111, GPL 124 @0x09F2, GPL 1 @0x02F8), on a released GemRB.

## Done when (since 2026-12-07)
- The three `REQUEST 6` sites translate (no TODO) to a movie that plays the FLI with its track; a DS2 scenario plays one through the script action to its end.

## Result (2026-12-10)
Done. `tools/fli2mve.py` re-encodes `2.FLI`-`4.FLI` as 8-bit Interplay MVEs (640x400, opcodes 0x0/0xC/0xE, palette per change) that stock GemRB's MVEPlayer plays from the game's `movies/`; `mvesnd.2da` plays CD tracks 38-40 beside them (`D2FLS<n>.ogg`). The translator maps DS2 `REQUEST(6, who, n)` to `StartMovie("D2FLI<n>")`: all three GPL sites translate (DS66.baf 2, D2RG4400.baf 3 in its 279 branch copies, D2RG4203/DS415 4), 0 CINEMATIC TODOs left. Evidence: ffmpeg decodes all 373 frames of D2FLI2.mve within 3/255 of the FLI (2x, 6-bit palette rounding); scenario `ds2_fli_movie` (reworked after verifier fail 1) lets the game start the movie: Player1 walks into D2RG42's Move14 region, whose translated D2RG4203 script sets GF003 and runs `StartMovie("D2FLI4")`; the engine-set `D2FLI4` variable is 1 and walk + movie took 39 s (track 40 ~34 s), movie found in Movies, D2FLS4.ogg in Override; proved (main FAIL 4/7 expects, this build PASS 7/7). The animation is stretched over its track (assumption; follow-up [ds2-fli-frame-timing](/tasks/ds2-fli-frame-timing.md)). Not checked by eye or ear on a visible screen.

## Original goal (2026-11-29, superseded)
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

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: Rewrite `ds2_fli_movie` so the movie starts the way the game starts it: set up the state that the translated script checks (for example the DS415/D2RG4203 block that sets GF003 and then calls `StartMovie("D2FLI4")`), let that script fire on its own, and check the engine-set `D2FLI4` variable and the play time. Drop the raw `do StartMovie` step and the `SetGlobal("DSFLI_OK")` / `Global("DSFLI_OK")` pair, which only reads back the scenario's own write; then prove the rewritten scenario again (main FAIL, branch PASS).

- check-done-when: pass - My `build_ds2.py ab` (exit 0) wrote D2FLI2/3/4.mve (373/575/284 frames, tracks 38/39/40) and mvesnd.2da mapping D2FLI<n> to D2FLS<n>; the translated scripts contain StartMovie D2FLI2 ×1 (DS66), D2FLI3 ×279 (D2RG4400) and D2FLI4 ×3 (D2RG4203, DS415), with 0 CINEMATIC TODO lines left; `harness.py --ds2 ds2_fli_movie` exited 0 with every expect ok, including that the movie ran its whole length.
- check-scenarios: fail - `tests/scenarios/ds2_fli_movie.json` starts the movie with a raw `{"do": "StartMovie(\"D2FLI4\")"}` instead of letting a translated script reach its StartMovie (DS415.baf:157 or D2RG4203.baf:64, after `SetGlobal("GF003")`); its final expect `Global("DSFLI_OK","GLOBAL",1)` only reads back the scenario's own `SetGlobal`.
- check-loosened: pass - `git diff main...HEAD -- tests/` adds only the new `ds2_fli_movie.json` and changes no existing scenario.
- check-todo-delta: pass - `todo_summary.py ds2` gives main (build 5acd42b9) 4232 sites and this branch 4229 (-3, the three CINEMATIC sites), and the task's Result records that 0 CINEMATIC TODOs are left.
- check-followups: pass - The only filed task, `ds2-fli-frame-timing`, is about matching DSUN.EXE's frame pacing, which is outside this task's "Done when" (movies translate and play to their end).
