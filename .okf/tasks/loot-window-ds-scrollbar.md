---
type: task
title: 'Loot window: DS stone scroll bars instead of the demo gold ones'
description: 'The loot window scroll bars (controls 52/53) use the demo pack gold scroll bar art. The store uses the DS stone one (DSSCRL). Give the loot window the same.'
status: draft
task_state: done
parent: loot-window-overflow-scroll
priority: 7
size: S
touches: [gemrb/GUIScripts/darksun/DSLoot.py, gemrb/GUIScripts/darksun/DSUIMix.py, tests/scenarios]
tags: [ui]
verify: [loot_overflow_scroll, ds2_loot_overflow_scroll, loot_bone_frame, ds2_loot_bone_frame]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Loot window: DS stone scroll bars instead of the demo gold ones

**Opened (agent, 2026-12-12):** follow-up of [loot-window-overflow-scroll](/tasks/loot-window-overflow-scroll.md).

## Why
`loot_overflow_scroll` / `ds2_loot_overflow_scroll` show the pile and backpack scroll bars inside the bone frames, working, but drawn in the demo window pack's gold carved art (the CHU's own scroll bar). The store window and DS text areas use `DSSCRL` (tools/storeui.py: stone arrows with an orange triangle, a 13007 slot trough, 20 px wide), so the loot window is the one place with the gold bar. It reads fine on the bone; this is about matching the other DS windows.

## Do
- Find out whether a CHU scroll bar can be swapped for a DSSCRL one from Python: e.g. create a scroll bar (`GemRB.CreateView(id, IE_GUI_SCROLLBAR, frame, DSUIMix.SCROLLBAR)` as `DSUIMix.TextArea` does) in the window under the ids 52/53 that `Container.py` looks up, after removing the CHU ones, with the same `SetVarAssoc` / `OnChange`.
- If it works, use it in `DSLoot.Dress`; extend the two overflow scenarios to check the bar's art and that scrolling still takes the 7th item.

## Done when
The overflow shots show DS stone bars in both games, both overflow scenarios and the loot_bone_frame pair pass. If Python cannot replace the bar, say so in the result and close it.

## Result

**Result (agent, 2026-12-17):** done: Python can replace the bar. `DSLoot._ds_bar` removes the CHU scroll bar (`GemRB.RemoveView`) and adds a `GemRB.CreateView(cid, IE_GUI_SCROLLBAR, frame, DSUIMix.SCROLLBAR)` (DSSCRL, 20 px) under the same id 52/53 with `OnChange(Container.RedrawContainerWindow)`; `_open` then reruns the stock `UpdateContainerWindow` so the new bars get their `SetVarAssoc` ranges. Evidence: the overflow scenarios now assert both bars are 20 px wide and count DS orange (255,166,0) arrow pixels in each bar rect of the shot: 52 per bar in DS1, min 40 passes in DS2; the same rects in the 2026-12-15 main shots (gold bars) hold 0. Scrolling still takes the 7th item; loot_overflow_scroll, ds2_loot_overflow_scroll, loot_bone_frame and ds2_loot_bone_frame all PASS.
