---
type: task
title: 'Store window: Dark Sun look'
description: 'Replace the store window placeholder panel with Dark Sun-style art, the way the dialog window is being matched to the original.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/store-window.md]
touches: [tools/storeui.py, tools/build_game.py, gemrb/override/guistore.chu, gemrb/override/storewin.png]
tags: [shops, ui, art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:00:00Z
sources:
  - id: store-window
    resource: /tasks/store-window.md
    title: 'Store window (left open there)'
---

# Store window: Dark Sun look

## Goal
The [store window](/tasks/store-window.md) uses a plain brown placeholder background (`storewin.png`) and the demo's slot, button and scrollbar BAMs. Make it look like Dark Sun's UI.

**Result (2026-12-01):** DS1 has no separate shop screen: it trades in its inventory screen (WIND 13500, title "SELL"). The store window keeps the BG2 layout and is dressed in that screen's art, built from RESOURCE.GFF by `storeui.art` in Stage A (backdrop BMP 13001, dialog stone panes, BMP 10001 title bar, BMP 5016 button BAM `DSSTBTN`, DS orange/yellow text); the committed placeholder `storewin.png` is gone. Differences left (demo slots and scrollbars, no DS item grid, no reference capture of the original) are in [GemRB custom GameType](/engine/gemrb-custom-gametype.md); follow-up [store-window-ds-slots](/tasks/store-window-ds-slots.md).

## Context
- `tools/storeui.py` writes the layout (`guistore.chu`) and the background; rerun it after changes. The controls are positioned in that script, `DSStore.py` only fills them.
- First find out whether the original DS1 had a trade/barter screen: if it did, match it (layout and art) as far as GemRB's CHU allows; if not, reuse the frame and panel art of the DS screens we do match.
- Same kind of work as [Dialog window: Dark Sun look](/tasks/dialog-window-look.md); share the art extraction with it rather than doing it twice. Longer-term art questions: [Phase 6: new art](/tasks/phase-6-art.md).

## Approach
Extract or rebuild the DS frame art into the background PNG (and BAMs for buttons if the DS ones differ), keep the control layout working, compare screenshots.

## Done when
A `store_window` screenshot shows the DS-style window (next to a reference picture of the original if there is one), the differences left are written down, and all scenarios pass.

## Depends on
- [Store window (BG2-style shop UI)](/tasks/store-window.md)
