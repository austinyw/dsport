---
type: task
title: 'DS2 area transition progression cinematics'
description: 'Turn Dark Sun 2 area-transition voicelines and static images into brief one-shot cinematics that play at specific progression intervals instead of repeating on every transition.'
status: draft
task_state: open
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
