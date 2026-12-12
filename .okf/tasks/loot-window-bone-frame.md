---
type: task
title: 'Loot window in the bone frame'
description: 'Give the container (ground pile, corpse, chest) window the DS2 bone frame instead of the GemRB demo look.'
status: draft
task_state: in-progress
priority: 5
size: M
depends_on: [/tasks/ui-ds2-frame-art.md]
touches: [gemrb/GUIScripts/darksun, tests/scenarios]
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
