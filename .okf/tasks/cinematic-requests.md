---
type: task
title: 'Cinematics (REQUEST 6)'
description: 'Show DS cinematic pictures (CMAT/CPAL 200, 300) and the ending (100) from scripts.'
status: draft
task_state: open
priority: 3
size: M
depends_on: []
touches: [tools/translate/actions.py, tools/build_game.py]
tags: [translator, art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T01:00:00Z
---

# Cinematics (REQUEST 6)

## Goal
`REQUEST(6, who, n)` shows cinematic n: 200 (a ruined temple, GPL 177) and 300 (Kraxis, GPL 62) are full-screen pictures held about 14 s; 100 is the ending (GPL 62). 4 TODOs.

## Context
- Split off [Remaining REQUEST codes](/tasks/request-codes.md).
- dsun-exe-reference, "Cinematics" table (200, 300): `CMAT` n, BMP format 320 × 200, palette `CPAL` n, fade out, picture, fade in, 1 000 retraces, fade out, map redrawn. 1000 replaces n when `DS:1162` is 0.

## Approach
Native options first: `TextScreen` (a 2DA-driven picture screen, BG2 chapter screens) with the converted picture as its MOS/BAM, or a GUIScript window; the ending could use `EndCredits` once there is an ending sequence.

## Done when
200 and 300 show their picture from the script and the game continues; a scenario shows it (screenshot).

## Depends on
- Nothing: this task can start now.
