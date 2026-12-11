---
type: task
title: 'DS2 FLI cinematics: decode the player''s timing values (1000 / 4000 / [ds:13F2])'
description: 'The port stretches 2.FLI-4.FLI over their CD tracks (an assumption); decode how DSUN.EXE''s FLI player uses its timing value so the frame pacing matches the original.'
status: draft
task_state: proposed
parent: ds2-area-transition-cinematics
priority: 9
size: S
touches: [tools/fli2mve.py]
tags: [ds2, cinematics, re]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T17:00:00Z
---

# DS2 FLI cinematics: decode the player's timing values

## Goal
Frame pacing of the port's DS2 movies matches DSUN.EXE's FLI player.

## Context
- [ds2-area-transition-cinematics](/tasks/ds2-area-transition-cinematics.md) made `tools/fli2mve.py`: each MVE's frame time is the CD track's length / the FLI's frames (2: 104.9 ms, 3: 116.3 ms, 4: 120.0 ms; the FLI headers say 100 ms). [DS2 CD audio tracks](/engine/ds2-cd-audio.md): the player (overlay 27 entry 0x264, file 0x831D4) "runs the animation against the drive's track position", with timing values 1000 (3.FLI), 4000 (5.FLI) or `[ds:13F2]`.
- Justification: if the original plays at the header rate and holds the last frame (or loops) until the track ends, the port's slower animation is visibly off, most for 4.FLI (+20 %).

## Approach
1. Disassemble the player around file 0x831D4: how the timing value and the CD position pick the frame shown.
2. If it differs from a uniform stretch, change `fli2mve.encode` (per-frame times are not possible in MVE: pad with repeated frames or hold the last one).

## Done when
The pacing rule is documented in ds2-cd-audio.md and `fli2mve` follows it (or the stretch is confirmed).
