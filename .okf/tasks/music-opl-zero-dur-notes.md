---
type: task
title: 'Music: OPL2 fallback drops duration-0 XMIDI notes'
description: 'parse_xmi skips XMIDI notes with duration 0 (372 drum hits and accents in 19 GSEQ tracks); the General MIDI route keeps them since 2026-12-10. The OPL2 fallback (no FluidSynth, DS_MUSIC=opl) still loses them.'
status: draft
task_state: proposed
parent: music-gm-render
priority: 5
size: S
depends_on: []
touches: [tools/music.py]
tags: [audio, music]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# Music: OPL2 fallback drops duration-0 XMIDI notes

## Goal
The OPL2 render (`render_segment`, fed by `parse_xmi`) plays the duration-0 notes too, as the General MIDI route does.

## Context
- [music-gm-render](/tasks/music-gm-render.md) found that `xmi_events` dropped XMIDI notes with duration 0 (crash cymbals, snares, toms); the user heard the GM build as worse than their pick for it. Fixed there with `ZERO_DUR_HOLD`.
- `parse_xmi` (`tools/music.py`, `if vel > 0 and dur > 0`) has the same filter, so the OPL2 fallback (Linux/macOS without FluidSynth, `install.py --opl-music`) still loses 372 notes.
- An OPL2 voice needs a key-on length: give duration-0 notes a short one (drums are one-shot on OPL2 too), or hold to the key's next event as `xmi_events` does.

## Justification
Only matters for players without FluidSynth; low priority since the GM route is the default on Windows.
