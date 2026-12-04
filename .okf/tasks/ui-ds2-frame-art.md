---
type: task
title: 'UI: find and extract the paper and bone window frames'
description: 'DS2 draws notes and item pop-ups on torn parchment and the loot window in a frame of lashed bones; find that art in RESOURCE.GFF (DS2, and DS1 if it has it) and write it as build output the GUI can use.'
status: draft
task_state: done
priority: 5
size: S
depends_on: []
touches: [tools/dialogui.py, .okf/reference/ds2-captures.md]
tags: [ui, art, ds2]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T00:00:00Z
---

# UI: find and extract the paper and bone window frames

**Opened (agent, 2026-12-04):** follow-up of [ds2-captures-2026-12-04](/tasks/ds2-captures-2026-12-04.md).

## Goal
User (2026-12-04): "i like the paper border for notes and bones border for looting items, and while those might not translate directly to gemrb they should be used elsewhere if possible."

Reference shots in `ref/captures/ds2-gog-2026-12-04/` ([DS2 screen captures](/reference/ds2-captures.md)): 018 bone loot frame (3 x 2 slots), 019 paper item pop-up, 020 full-width paper note, 011-015 the paper sheet in the inventory.

## Do
- Find the frames in DS2's RESOURCE.GFF (BMP / window resources) and their palette; check whether DS1 ships the same or its own versions (the DS1 decree scroll, DS1 capture 005).
- Write them out with the build's other UI art (`touches` is a guess: wherever the store and dialog panels are written), as pieces a window of another size can be built from: corners, edges, fill for the paper; the bone frame as a whole and, if it tiles, its poles.
- Record resource ids, sizes and palette in the captures page or a UI concept.

## Done when
The build writes the paper and bone frame images for both games (or says which game lacks them), and the ids are written down.

## Depends on
- Nothing.

## Result (2026-12-04)
Done: `dialogui.frames()` (run by `dialogui.main` in Stage A for both games) writes the paper pieces `DSPAP*` (BMP 15001), the bone pieces `DSBON*` (BMP 13008, per-game rims), and whole `DSBONE`, `DSPAPI` (15000), `DSSCROL` (17000), `DSNOTE` (12001, DS2 only: DS1 lacks the full-width note sheet). Ids, sizes and limits in [DS2 screen captures](/reference/ds2-captures.md) "Window frames"; `dialogui.assemble()` builds any-size windows from the pieces (checked at 240x180, 180x90, 80x45 for both games).
