---
type: task
title: 'DS2 FLI player: decode the 2.FLI-only flag [ds:6298] and what happens to the CD after the player returns'
description: 'The cinematic caller sets [ds:6298] = 1 for 2.FLI only and nothing reads it directly; find its reader and whether it changes how 2.FLI plays, and whether the CD track stops when the FLI player returns.'
status: draft
task_state: proposed
parent: ds2-fli-frame-timing
priority: 8
size: S
touches: [tools/fli2mve.py]
tags: [ds2, cinematics, re]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# DS2 FLI player: the 2.FLI flag and the CD after playback

## Goal
Know whether 2.FLI plays differently from the others in DSUN.EXE and whether the track is cut when the animation ends, so the port's D2FLI2 and its sound_override match.

## Context
- [ds2-fli-frame-timing](/tasks/ds2-fli-frame-timing.md) decoded the pacing ([DS2 CD audio tracks](/engine/ds2-cd-audio.md), "FLI pacing"). The caller (file 0x72591) sets `byte [ds:6298]` to 1 when n = 2, else 0; no `[0x6298]` operand exists elsewhere in the EXE, so it is read through a pointer (the FLI header buffer starts at `ds:6299`), probably by the frame decoder (file 0x831BF -> 0x83092 area).
- After the player returns, the caller calls `0x5d8:0xf7` (overlay) and sets mode 0x113; whether this stops the CD track is unknown. GemRB stops the sound_override when the movie ends, cutting the tails of tracks 39-41.
- Justification: small; only worth it if 2.FLI (track 38, ending before the animation) looks or sounds wrong in the port.

## Approach
1. Disassemble the frame decoder and `0x5d8:0xf7` (segtab record 0x5d8/8, cls 3 stub) with `ndisasm`.
2. Document in ds2-cd-audio.md; change `fli2mve` only if playback differs.

## Done when
Both are documented, and the port follows any difference found.
