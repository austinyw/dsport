---
type: task
title: 'Show the DS load screen on area changes (the chosen route)'
description: 'Build whichever route the user picks in area-change-load-screen so a region change shows DS2''s clawed hand and orb, with a scenario that leaves an area.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/area-change-load-screen.md]
touches: [gemrb/GUIScripts/darksun/LoadScreen.py, tests/scenarios/area_load_screen.json]
tags: [art, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T01:00:00Z
---

# Show the DS load screen on area changes (the chosen route)

## Goal
A region change shows the load picture, done the way the user chose in [area-change-load-screen](/tasks/area-change-load-screen.md).

**Result (2026-12-02): not built.** The user chose "first load only" in [area-change-load-screen](/tasks/area-change-load-screen.md).

## Context
- [Area transition screens](/engine/area-transition-screens.md), "What the port does"; `gemrb/GUIScripts/darksun/LoadScreen.py`, `tools/loadui.py`.
- Route 1 (upstream MR) follows [GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md): a `pr-<slug>` worktree, then `needs-user` for the push, and our cfg sets the new bit once a release ships it.
- Route 2 (port-side): detect entry into an area that has not been visited yet in this game. For example, keep a set of visited areas in `LoadScreen.py`, seeded by `StartLoadScreen` and reset on a new game or load. Then show the full frame (`DSLD10`) for `HOLD_MS`.

## Done when
`area_load_screen` takes the party out of D1RG2A through the slave-pen corridor exit (as `exit_side_effects` does: gflag[11] = 1, 'Yes'), the screen shows for D1RG29 (screenshot), it closes, and all scenarios pass.

## Depends on
- [area-change-load-screen](/tasks/area-change-load-screen.md) (needs-user).
