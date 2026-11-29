---
type: task
title: 'Music and sound'
description: 'Convert DS music (XMI) and sound effects (VOC) and translate MUSIC/SOUND/MUSIC_LEVEL.'
status: draft
task_state: done
priority: 3
size: L
depends_on: []
touches: [tools/music.py, tools/build_game.py, tools/translate/actions.py, tools/translate/driver.py, tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/music_sound.json]
tags: [audio]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Music and sound

## Goal
Areas play their music; scripted sounds play.

Result (2026-11-29): Added `tools/music.py` (111 `BVOC` → `D1S<nnn>.WAV` via `voc.py`; 23 `GSEQ` XMI tracks synthesized via pure-Python + numpy OPL2 FM using DS1's `STDPATCH.AD`, sliced into 108 `.mus` intensity playlists + `theme.mus` + `songlist.2da`; 45 `RDAT` region song mappings written to ARE headers). Translated `SOUND` → `PlaySound("D1S<nnn>")`, `MUSIC` and `REQUEST 16 (MUSIC_LEVEL)` → `PlaySong(idx)` (5,038 `PlaySound` + 31,933 `PlaySong` actions, 0 new TODOs, 0 `TOO BIG`/`RECURSION`, `dlint` 0 issues). Added `log` expect to `harness.py`/`DSHarness.py` and scenario `music_sound`; 69/69 scenarios pass.

## Context
dsun_music (MIT) for XMI extraction; VOC → WAV already decodes.

## Done when
A scenario hears (logs) a sound action; area songs set in ARE headers.

Note (2026-11-27, [request-codes](/tasks/request-codes.md)): REQUEST 16 (MUSIC_LEVEL, the XMIDI intensity section of the region track, 382 uses) is translated as a no-op in `actions.map_action`; map it here once areas have music (dsun-exe-reference "Music level").

## Depends on
- Nothing: this task can start now.
