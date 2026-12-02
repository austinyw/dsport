---
type: task
title: 'Store window: DS item slots, scrollbar and a reference capture'
description: 'Replace the demo INVSLOTB slots and SCRLBAR1 scrollbars in the store window with Dark Sun art, and compare with a capture of the DS1 inventory/SELL screen.'
status: draft
task_state: done
priority: 7
size: M
depends_on: [/tasks/store-window-look.md]
touches: [tools/storeui.py, gemrb/override/guistore.chu]
tags: [shops, ui, art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-01T12:00:00Z
sources:
  - id: store-window-look
    resource: /tasks/store-window-look.md
    title: 'Store window: Dark Sun look'
---

# Store window: DS item slots, scrollbar and a reference capture

## Goal
The [Dark Sun look](/tasks/store-window-look.md) dressed the store window in DS1 inventory art (BMP 13001 backdrop, stone panes, BMP 5016 buttons) but the item slots (INVSLOTB) and scrollbars (SCRLBAR1) are still the demo's, and nobody has compared it with the original's screen.

Result (2026-12-01): the slots are DSSLOT (BMP 13007) and the scrollbars DSSCRL (built from BMP 5016 stone; DS1 has no scrollbar or arrow art), built by `storeui.art`; the `store_window` shots show them. The capture of the original needs the user: split into [store-window-ds1-capture](/tasks/store-window-ds1-capture.md).

## Context
- DS1 trades in its inventory screen: RESOURCE.GFF WIND 13500 ("SELL"), item grid BMP 13008, buttons BUTN 13300-13304 (DROP/SPLIT/MORE/SELL); see [GemRB custom GameType](/engine/gemrb-custom-gametype.md).
- `tools/storeui.py` `art()` builds the store art in Stage A; BAMs via `ie.formats.write_bam` (see the DSSTBTN button there).
- BMP 13001's outer ragged band renders dark red (PAL 1000 index 16); a capture shows whether the game draws it so.

## Approach
Cut a slot frame from BMP 13008 into a slot BAM (normal/selected frames), check whether DS has scroll arrows (BUTN ids near 13300) for a scrollbar BAM, and get a screenshot of DS1's inventory/SELL screen (DOSBox, or ask the user) to compare.

## Done when
A `store_window` screenshot shows DS slots and scrollbar, it sits next to a capture of the original, differences are written down, and all scenarios pass.

## Depends on
- [Store window: Dark Sun look](/tasks/store-window-look.md)
