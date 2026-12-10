---
type: task
title: 'UI mix: party portrait column in the DS style'
description: 'The party portraits with HP bars, selection and status, in the chosen layout and DS frame art. Layout (user, 2026-12-06): mockup A, BG2 columns: a portrait column on the right, see [UI mix](/ideas/ui-mix.md) "Layout mockups".'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSPortraitColumn.py, tests/scenarios/ui_portrait_column.json]
tags: [ui]
verify: [ui_portrait_column]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: party portrait column in the DS style

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
The party portraits with HP bars, selection and status, in the chosen layout and DS frame art. Layout (user, 2026-12-06): mockup A, BG2 columns: a portrait column on the right, see [UI mix](/ideas/ui-mix.md) "Layout mockups".

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Portraits select, show HP and status, open the inventory on double-click (BG2), and use the DS frame.
- Scenario: clicking a portrait selects that PC (a game-set check, e.g. the selected PC) through the real button.

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

## Result (2026-12-10)
**Result:** done. `gemrb/GUIScripts/darksun/DSPortraitColumn.py` (run by `DSUIMix.Install`): a 150 px DS stone column at the right edge above mockup A's 230 px bottom panel, alias `PORTWIN`, one slot per party member: the face (DS1 as its 2x `D1PnnnM`) in the `DSUPFRM` frame, a 2 px gold rim on the selected PCs, the BG2 blood overlay (the face reddens bottom-up with lost HP), DS1's yellow "HP/max Okay" line (Dead / Stone / Helpless / Panic / Poisoned / Down replace Okay, in grey), a name + HP tooltip and the 1-4 hotkeys. Click selects (target modes act on the PC), shift/ctrl click adds, double click opens the inventory on that PC, hover flashes the PC on the map. `Install` points `PortraitWindow.UpdatePortraitWindow` at `Update`, so the engine's EF_PORTRAIT refresh and `SelectionChanged` redraw it.
- Scenario `ui_portrait_column` (DS1) passes: a real click on PC 2's portrait selects only PC 2; PC 3's line follows its HP drop through the engine's refresh (`3/11 Okay`); a real double click on PC 3's portrait opens `WIN_INV` with PC 3 selected. Shots `ui_portrait_column` (gold rim on PC 2, PC 3's face two-thirds red) and `ui_portrait_column_inventory` (inventory on Navo, rim on PC 3).
- Harness: a press step takes `"double": true` (two clicks back to back; `DSHarness.Press` + `harness.post_click(clicks=)`), documented in scenario-format.md.
- Found on the way (gemrb-facts.md): a button whose background has a transparent pixel under the click is missed by `View::HitTest` (the frame's opening ate every click), and borders are not drawn on a `NO_IMAGE` button; the frame is therefore its own event-ignoring button over the face.
- At 1280x720 (the harness) the four slots fit only with no gap; the column logs `[DSPortraitColumn] N slots need` when a party does not fit.

## Finish

### Finish refusal 1 (2026-12-10)

Reason: USED verify-missing ui-portrait-column ui-portrait-column: merge refused (nothing merged), the suite gate (finish-suite-gate): new scenario ui_portrait_column has no prove entry (D:\Downloads\gemrb\dsport\.claude\worktrees\ui-portrait-column\build\prove.json): run `tools/harness.py --prove ui_portrait_column` in the worktree (after its build), or, for a scenario of behaviour that already worked, add `"covers_existing": "<reason>"` to it task ui-portrait-column has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit
