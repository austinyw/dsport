---
type: task
title: 'DS2 CD tracks 22-36 and 41: find what plays them'
description: 'Find the trigger of DS2''s DJ class-2 songs 21-35 (CD tracks 22-36) and of 5.FLI (track 41), which static analysis did not reach.'
status: draft
task_state: done
priority: 6
size: M
depends_on: []
touches: [.okf/engine/ds2-cd-audio.md, .okf/engine/area-transition-screens.md, .okf/tasks/ds2-music-director.md]
tags: [audio, ds2, research]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
---

# DS2 CD tracks 22-36 and 41: find what plays them

## Goal
Each of CD tracks 22-36 (DJ.DAT class-2 songs 21-35, 60-65 s each) and track 41 (`5.FLI`) has a known trigger in [DS2 CD audio tracks](/engine/ds2-cd-audio.md).

**Result (2026-12-01, static):** none of them is played by 1.10. Class 2 is the DJ's mode-2 pool, cut off by an unconditional early return; the `ds:A354` list code (really `1660:0004`, segment 15af is only 0xB14 long) and `3a6e:022D` have no caller; `5.FLI` is debug-switch only. Details in the concept's "Unreachable songs"; whether the port uses tracks 22-36 anyway: [ds2-class2-songs-decision](/tasks/ds2-class2-songs-decision.md).

## Context
- The DJ picker (file 0x1D54C) returns at once in mode 2, so it never reaches the class-2 records; their B (chance) and C (bucket) fields and region variants (56, 66, 1) suggest a probability-gated event, not exploration.
- Candidate: the (song, speech id) list at `ds:A354` filled by `15af:0B14` (file 0x1B804), which steps through pairs and plays the song plus a speech line; no static caller found (resident far calls, near calls, overlay selector calls and stored pointers all checked). It may be the loading-screen sequence ("CD audio during loading screens") or the credits.
- `5.FLI`: the cinematic function (overlay 18 stub 44) has two callers, main (debug switch) and GPL `REQUEST(6, …, n)` with n = 2, 3, 4 only.
- No disassembler is installed and installing packages was refused in the unattended session; the byte-scan helpers are described in the concept.

## Approach
Runtime: DOSBox(-X) debugger, breakpoint on the CD play routine `1660:0250` (file 0x1BA50; relocate by the load segment) or log `[ds:348E]` calls, then play through a region change, a battle start/end and the ending. Or statically: trace the overlay code that calls `1834:0001` with mode 2 and what runs next, and search for indirect calls through a table holding `15af:0B14`.

## Done when
The concept's table marks tracks 22-36 and 41 with a confirmed trigger, or records why one cannot be found.
