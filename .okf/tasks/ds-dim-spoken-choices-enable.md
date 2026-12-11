---
type: task
title: 'Turn on dimmed dialog replies in the port once a GemRB release has it'
description: 'When a GemRB release contains the #1245 change (GUIEnhancements bit 128, TA_LB_SPOKEN), add the bit to the GUIEnhancements value build_game.write_cfgs writes and the TA_LB_SPOKEN row to our override colors.2da.'
status: draft
task_state: needs-user
parent: upstream-dim-spoken-dialog-choices
priority: 4
size: S
depends_on: [/tasks/upstream-dim-spoken-dialog-choices-submit.md]
touches: [tools/build_game.py, gemrb/override/colors.2da]
tags: [dialog, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Turn on dimmed dialog replies in the port once a GemRB release has it

## Goal
Dark Sun players see the dialog replies they already picked dimmed in "ask another question" loops.

## Why
The user wants this feature (2026-12-10) and decided the port turns it on in its own cfg. The upstream work is in
[upstream-dim-spoken-dialog-choices](/tasks/upstream-dim-spoken-dialog-choices.md): off by default upstream, bit 128.

## Steps
- Wait until a released GemRB has the change (players run a released GemRB, never our own build).
- `build_game.write_cfgs`: add 128 to the `GUIEnhancements` value it writes (31 today).
- `gemrb/override/colors.2da` ends at `EMPTYCONTAINER`: GemRB looks GUIColors up by row, so without a
  `TA_LB_SPOKEN` row the dimmed replies come out ColorRed. Append the row with a dim shade that suits the DS orange
  options (pick it against a screenshot).
- A scenario: talk to an NPC with a reply loop, pick a looping reply, check the reply is dimmed when the node comes back.

## Blocked (2026-12-11)
Claimed by a worker, but the first step's condition is not met: `gh pr view 2675 -R gemrb/gemrb` says state OPEN, mergedAt null, and the latest GemRB release is v0.9.5 (2026-03-23), which predates the PR. Nothing changed in the port (turning on bit 128 now would do nothing on a released GemRB, and we never ship our own build).

Open question for the user: keep this task parked as needs-user until #2675 is merged and a release contains it (then set it back to open), or give it a depends_on/state the board treats as not claimable so workers stop picking it up.
