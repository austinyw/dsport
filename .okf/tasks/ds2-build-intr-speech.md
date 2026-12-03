---
type: task
title: 'DS2 build: install the INTR transition lines and check them in play'
description: 'Have the DS2 Stage A write intr<n>.wav from the CD image, play INTR49 on a new game''s first area, and prove a region change starts its line in a scenario.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/ds2-region-entry-speech.md, /tasks/ds2-start-new-game.md]
touches: [tools/build_game.py, tools/cdimage_intr.py, tests/scenarios/]
tags: [audio, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# DS2 build: install the INTR transition lines and check them in play

**Answered (user, 2026-12-03): start DS2 now.** [ds2-build-stage-a](/tasks/ds2-start-new-game.md) is open; this task is back to `open` and waits for it.

## Was needs-user (2026-12-03)
No DS2 Stage A exists: `tools/build_game.py` still builds DS1 only (DS2_DATA is read just for portraits and load screens), so there is nowhere to install `intr<n>.wav` and no DS2 game to run a scenario in. Per this task's own Context, it stops here instead of building the DS2 pipeline.
- Question: start the DS2 build now? It is filed as [ds2-build-stage-a](/tasks/ds2-start-new-game.md) (`later`, under the Phase 5 epic, needs splitting). Set it `open` (after splitting) to go ahead; this task then waits on it and goes back to `open` once a DS2 build runs.
- Tried: nothing beyond checking `tools/build_game.py`; no code changed.

## Goal
Entering a DS2 region after a scripted exit plays Dregoth's line over the new region, and a new game's first area plays INTR49, in the built game.

**Result (2026-12-03):** `tools/build_ds2.py` Stage A installs 43 `intr<n>.wav` from `game.gog` (skips with a note without the image) and prepends an INTR49-once block (global `DS2INTR49`) to D2RG32's area script. `ds2_intr_speech` (new) crosses info point 1911 in D2RG3C to D2RG33: `PlaySound(intr35)` found in Override, the party acts in D2RG33; `ds2_new_game` now checks INTR49 and its guard. `harness --all --ds2`: 4/4 pass. DS1 `--all` not run: the change touches only `build_ds2.py` (no DS1 build path).

## Context
- [Area transition screens](/engine/area-transition-screens.md): how DS2 picks the line (`REQUEST 39` before `TELEPORT`), the new-game id 49, and the INTR42 easter egg (not ported).
- [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md) left the pieces: the translator emits `PlaySoundNotRanged("INTRn")` for literal ids, and `tools/cdimage_intr.extract_intr(img, out)` writes `intr<n>.wav` (GOG `game.gog`, Steam `game.bin`; both are the same bytes).
- `tools/build_game.py` builds DS1 only (2026-12-02). If no DS2 Stage A exists when this is picked up, set `needs-user` and say so rather than building the DS2 pipeline here.

## Approach
In the DS2 Stage A, call `extract_intr` on the CD image beside the install (skip quietly when it is missing: no CD image, no lines) into the override. For the new game, play `INTR49` once from the start-up path (`Start.py` or the first area's entry script, guarded by a global). Add a scenario that runs a scripted exit (e.g. GPL 30's "Continue north?" to region 55) and checks the log for `PlaySound(INTR16)`/`INTR39` and that play continues.

## Done when
A DS2 scenario crosses a scripted exit, GemRB.log shows the INTR sound starting, and the party acts in the new region while it plays.

## Depends on
- [ds2-region-entry-speech](/tasks/ds2-region-entry-speech.md)
- A DS2 build (Stage A + translator run over DS2), which does not exist yet.
