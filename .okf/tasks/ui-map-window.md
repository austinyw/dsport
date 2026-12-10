---
type: task
title: 'UI mix: area map window in a DS frame'
description: 'The area map window (party position, notes) in a DS frame.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSMapWindow.py, tests/scenarios/ui_map_window.json]
tags: [ui]
verify: [ui_map_window, map_window]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: area map window in a DS frame

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The area map window (party position, notes) in a DS frame.

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Show the area map with the party; travel to a known exit if the layout keeps it.
- Scenario: open the map in an area and check the window and party marker.

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

## Result (2026-12-10)
Result: `darksun/DSMapWindow.py` (installed by `DSUIMix`) lays GUIMA's map window out in the DS stone frame: 728x712, fits a 720 px screen, centred left of the portrait column; yellow "Area Map" title, the map at its full 672x582 with the engine's party marker and map notes, a stone Close button (`DSDLGBTN`); the world-map toggle and placeholder hidden (Dark Sun has no world map). The message window's map button opens it and Close shuts it, both real presses in scenario `ui_map_window` (shot checked: stone rims, party marker and the red note pennant on the minimap, no demo art). Exit travel is left out: GemRB's area map control has no travel. Found on the way: shrinking a CHU window scrolls its content view by the shrink, which drew every control 54 px left of its frame; fixed by laying the controls out before resizing and calling `ScrollTo(0, 0)` (written up in [UI mix](/ideas/ui-mix.md)).

## Finish

### Finish refusal 1 (2026-12-10)

Reason: REFUSED conflict .okf/ideas/ui-mix.md ui-map-window: merge conflict in .okf/ideas/ui-mix.md: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/ideas/ui-mix.md CONFLICT (content): Merge conflict in .okf/ideas/ui-mix.md Automatic merge failed; fix conflicts and then commit the result.

Resolved (2026-12-10): merged main, kept both the map window and the record window entries in ui-mix.md; DSUIMix's UI_MODULES has both modules.
