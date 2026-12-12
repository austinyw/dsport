---
type: task
title: 'Loot window in the bone frame'
description: 'Give the container (ground pile, corpse, chest) window the DS2 bone frame instead of the GemRB demo look.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/ui-ds2-frame-art.md]
touches: [gemrb/GUIScripts/darksun, tests/scenarios, tools/dialogui.py]
verify: [loot_bone_frame, ds2_loot_bone_frame, pickup_pile]
tags: [ui, art]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-04T00:00:00Z
---

# Loot window in the bone frame

**Opened (agent, 2026-12-04):** follow-up of [ds2-captures-2026-12-04](/tasks/ds2-captures-2026-12-04.md).

## Goal
User (2026-12-04) likes DS2's bone frame for looting (capture 018 in [DS2 screen captures](/reference/ds2-captures.md): six slots, 3 x 2, in a frame of lashed bones, opened next to the pile). Use it for the port's container window, in both games.

## Do
- Find how the port shows a container today (GemRB's container window, demo art) and what GemRB lets a game type change natively (window pack / CHU, GUIScript); never modify GemRB.
- Build the window with the bone frame from [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md). GemRB's container window also shows the PC's backpack and gold; DS2's shows the pile only. Keep what GemRB needs to work and frame it; note the difference.
- If the frame fits nowhere in the container window, say why and propose another use (the user: "used elsewhere if possible").

## Done when
A scenario opens a pile and its shot shows the bone-framed window; taking an item still works; all scenarios pass.

## Depends on
- [ui-ds2-frame-art](/tasks/ui-ds2-frame-art.md)

## Result
- **How the port showed a pile**: GemRB's shared `Container.py` (the core runs `Container.OpenContainerWindow`), GUIW window 8 of the demo pack: ground items 0-5 already in a 3 x 2 grid (the bone frame's own grid), the PC's backpack 10-13 (2 x 2), scroll bars 52/53, gold, encumbrance, container icon 50, Done 51. No GemRB change: a darksun GUIScript wraps it.
- **Art (Stage A)**: `dialogui.loot_window` writes `DSLOOT` (both games): DSBONE for the pile and, 12 px right, a second copy for the backpack half with its third slot column painted over with the frame's grey fill (room for the backpack scroll bar, gold and Done). A wider frame tiled from the DSBON pieces was tried first and showed steps and seams at every join. Slot positions per game in `dialogui.LOOT_SLOTS` (measured; DS1's DSBONE is the 3D render).
- **Window**: `gemrb/GUIScripts/darksun/DSLoot.py` (DSUIMix UI module) wraps `OpenContainerWindow`/`UpdateContainerWindow`: window 834x255 at the bottom centre, background DSLOOT, slot buttons on the bone slots with NO_IMAGE (the frame draws the slot, the item icon stays), scroll bars only when a list overflows, container icon and encumbrance labels hidden (the NUMBER font Container.py gives the latter drew nothing), Done a text button (its demo art is missing), alias `WIN_LOOT`.
- **Difference from DS2**: DS2's loot window is the pile only; GemRB's keeps the backpack half, which is how items are dropped into a pile. Both halves are bone framed.
- **Proof**: `loot_bone_frame` (DS1, D1RG0F's ring pile) and `ds2_loot_bone_frame` (D2RG01's pile PK3212_1): the window opens over DSLOOT, ground slot 0 sits in the frame's first slot, a real click on it takes the item, the pile is empty. DS1 shot: bone frame with the ring in slot 0, gold 100 and DONE in the backpack frame. DS2 shot: the same with gold 5000 in full (the gold label spans the column; the backpack scroll bar starts below it). `--prove loot_bone_frame` and `--prove --ds2 ds2_loot_bone_frame`: main FAIL, branch PASS.
- **Follow-up**: [loot-window-overflow-scroll](/tasks/loot-window-overflow-scroll.md) (proposed): the scroll bars, shown only when a list overflows, are not yet seen in a shot.
