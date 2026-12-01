---
type: task
title: 'Missing animation CHMB1G1 (0xc800) floods the log in manual play'
description: 'A manual session (arena, then D1RG1A) logged "Couldn''t create animationfactory: CHMB1g1 (0xc800)" 26,940 times (3 MB of GemRB.log): some creature uses animation id 0xC800, which the port has no BAM for.'
status: draft
task_state: open
priority: 4
size: S
depends_on: []
touches: [tools/actors.py, gemrb/override/avatars.2da]
tags: [animation, creatures, log]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T16:00:00Z
---

# Missing animation CHMB1G1 (0xc800) floods the log in manual play

## Goal
No creature in the port uses an animation id without sprites; the log stays free of `Couldn't create animationfactory` lines.

## Context
- Seen in the user's manual session on main's build (2026-12-01, `build/ds1/GemRB.log`, found while working [ultrawide-store-missing](/tasks/ultrawide-store-missing.md)): `[CharAnimations/ERROR]: Couldn't create animationfactory: CHMB1g1 (0xc800)`, 26,940 lines, so it repeats every frame while the creature is on screen. The session was a new game in the arena (D1RG2A), then a console jump of Player1 to D1RG1A [2300.1680] and a talk with Jark (DS106).
- Not looked into yet. `touches` is a guess: find which CRE has animation id 0xC800 (0xC800 is in GemRB's stock avatars range, prefix CHMB = BG "human male" paper-doll style; likely a default id written for a creature without a DS sprite, or the PC made by the new-game start), and whether the harness's run.log shows the same line in the scenarios that start in those areas.

## Done when
The cause is known and fixed (the creature gets a real DS animation, or a quiet placeholder), a scenario or a log check shows no `animationfactory` error in the arena and in D1RG1A, and all scenarios pass.
