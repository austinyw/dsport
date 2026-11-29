---
type: task
title: 'Harness click hits a creature at its real screen position'
description: 'The scenario `click` step clicks the window centre after MoveViewObject; after a dialog (EndDialog pans back) or near some spots it misses the creature. Click at its screen position instead.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/prisoner_free.json]
tags: [harness, verification]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T14:00:00Z
---

# Harness click hits a creature at its real screen position

## Goal
`{"click": "DS319"}` should click the creature itself, so scenarios can test what a player's click does (e.g. clicking the freed prisoner 319 straight after the free).

**Result (2026-11-28):** done. Creature clicks are aimed: the creature's Pos (SaveObjectLocation) minus the area point under the mouse resting on the window centre (GetAreaInfo) gives the screen offset, and the driver moves the window so that point sits on the hidden desktop's cursor (SDL clicks where the real cursor is, not at lParam: an off-centre posted click used to land on the centre). `prisoner_free` now clicks 319 with `"center": false` straight after the free and his dialog starts. See [Play-test harness](/testing/play-test-harness.md).

## Context
- Found in [freed-prisoner-talk-delay](/tasks/freed-prisoner-talk-delay.md). The click step turns off SF_CENTERONACTOR, runs `MoveViewObject(name,0)` on Player1, then harness.py posts a click at the window centre.
- After a dialog, `DialogHandler::EndDialog` pans the view back to where it was before (DialogHandler.cpp:188, `MoveViewportTo(prevViewPortLoc, false, DIALOG_MOVE_SPEED)`). That pan undoes the MoveViewObject, so the click lands near the PC.
- In D1RG2A near 318/319 (2142,996), even seconds later and with no dialog, the window centre after MoveViewObject was not on 319's feet. The click never started 319's dialog (probe scenarios nodlg*, moved, view0late).
- In the same build a click on a placed creature works, before and after a dialog (guarded_talk; a re-click probe on drummer DS325_2).
- GemRB picks the first actor in `Map::actors` whose feet ellipse covers the point (`Map::GetActor`).

## Approach
Let DSHarness compute the creature's screen position (its Pos minus the viewport origin; check whether the GUIScript API can give the viewport, or add a small API) and emit it with the click event; harness.py already supports `post_click(h, x, y)`. Wait for the EndDialog pan to finish before reading the viewport.

## Done when
A scenario clicks DS319 straight after the prisoner_free dialog and his dialog G0051982 starts; guarded_talk still passes.

## Depends on
- Nothing: this task can start now.
