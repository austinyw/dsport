---
type: task
title: 'Start menu like the original'
description: 'A start menu matching the original DS1 screen, with BG-style clickable buttons.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/Start.py, gemrb/override/start.chu, tools/startui.py, tools/build_game.py, tests/scenarios/start_menu.json, tests/scenarios/chargen_clicks.json]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Start menu like the original

## Goal
The start screen looks like DS1 ([idea](/ideas/startup-menu.md)).

Result (2026-12-01): done. DS1's main menu is RESOURCE.GFF WIND 3000: BUTN 2048-2051 drawn by ICON 2048-2051 (START GAME / CREATE CHARACTERS / LOAD SAVED GAME / EXIT TO DOS, fiery lettering stored upside down); the title card is CINE.GFF BMP 3 with CINE PAL 3. `tools/startui.py` writes `gemrb/override/start.chu` (800x600, centred with WINDOW_CENTER) and in Stage A `dstitle.png` (title card at 2x) and `dsstart.bam` (one cycle per entry: the lettering at 2x on BMP 5016 stone, frames up/pressed/disabled). Start game opens the pregen picker under the title card (Next party / Begin / Back, DSSTBTN); Create characters opens DSCharGen directly; Load is disabled until [start-menu-load-game](/tasks/start-menu-load-game.md). Scenario `start_menu` (shots menu, picker); `chargen_clicks` now presses Create characters (5) directly. Unconfirmed against the running original: whether DS1 draws the menu over the title card or a plain screen (WIND 3000's full-screen BUTN 2099 names an ICON 2099 that RESOURCE.GFF lacks). 86/86 scenarios pass.

## Done when
Screenshot of the new start menu.

## Depends on
- Nothing: this task can start now.
