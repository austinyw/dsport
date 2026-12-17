---
type: task
title: 'DS2 FLI cinematics: decode the player''s timing values (1000 / 4000 / [ds:13F2])'
description: 'The port stretches 2.FLI-4.FLI over their CD tracks (an assumption); decode how DSUN.EXE''s FLI player uses its timing value so the frame pacing matches the original.'
status: draft
task_state: done
parent: ds2-area-transition-cinematics
priority: 9
size: S
touches: [tools/fli2mve.py]
verify: [ds2_fli_movie, ds2_ending_movie]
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

## Result (2026-12-11)
Result: decoded; the stretch was wrong. DSUN.EXE's FLI player is not driven by the CD position: after starting the track it waits `delay` ms on a black screen (3.FLI 1000, 5.FLI 4000, else `[ds:13F2]` = 2800), then shows a frame every `[ds:13F4]` = 107 ms on a 1000 Hz timer (`0x258:0x992`: 1,000,000 / rate µs), ignoring the FLI header's speed; details and file offsets in [DS2 CD audio tracks](/engine/ds2-cd-audio.md), "FLI pacing". `tools/fli2mve.py` now encodes 107 ms frames led by round(delay / 107) black frames (D2FLI2 26 + 373, D2FLI3 9 + 575, D2FLI4 26 + 284, D2FLI5 37 + 1398); ffprobe counts 310 frames in the new D2FLI4. Not decoded: `[ds:6298]` (1 for 2.FLI only) and whether the CD stops when the player returns.
