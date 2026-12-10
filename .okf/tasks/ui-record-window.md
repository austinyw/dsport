---
type: task
title: 'UI mix: character record window with DS stats'
description: 'A character record that shows DS1 stats: race, classes and levels, abilities, THAC0, saves, proficiencies, thief skills, psionics and PSPs, in DS art.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/ui-mix-layout-choice.md, /tasks/art-ui-panels.md]
touches: [gemrb/GUIScripts/darksun/DSRecord.py, tests/scenarios/ui_record_window.json]
tags: [ui]
verify: [ui_record_window]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T13:00:00Z
---

# UI mix: character record window with DS stats

**Opened (user, 2026-12-05):** split from the epic [phase-4-rules-ui](/tasks/phase-4-rules-ui.md) when the user asked to break every epic into real tasks; priority set by the agent.

## Goal
A character record that shows DS1 stats: race, classes and levels, abilities, THAC0, saves, proficiencies, thief skills, psionics and PSPs, in DS art.

## Context
The in-game UI today is mostly the GemRB demo's placeholder ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Overall UI"); the goal is a mix of the original and BG2 ([UI mix](/ideas/ui-mix.md)). DS1 panel art is in RESOURCE.GFF (WIND/BUTN/BMP; `tools/dialogui.py` and `tools/storeui.py` show how to cut it). Build to the layout chosen in [ui-mix-layout](/tasks/ui-mix-layout.md).

## Do
- Built on the demo record window or a new CHU, DS art frame.
- Scenario: open it for a pregen and check the shown values against the CRE.

## Done when
The window or bar works through the real buttons in a scenario, a shot shows the DS look, and all scenarios pass.

## Result (2026-12-10)
**Result:** done. `gemrb/GUIScripts/darksun/DSRecord.py` (run by `DSUIMix.Install`): a centred 960x640 DS stone window (`DSUIMix.Frame`), alias `WIN_REC`, built at runtime (the demo pack has no GUIREC). Left: the PC's name in yellow, race, classes and levels ("Cleric 2 / Thief 2"), alignment, XP, HP, AC, THAC0, the six abilities (18/xx strength) and the five 2e saving throws; right: proficiency stars, thief skills (thief classes; "none" otherwise), PSPs (`DSPsionics.GetPSP`) and the known psionic powers. All modified stats. Previous / Next select that PC and move the record to it; Close (or Escape) closes it. `Install` sets `GUICommonWindows.OpenRecordsWindow = DSRecord.Toggle`, which the record menu button ([ui-menu-buttons](/tasks/ui-menu-buttons.md)) is to call: no in-game button opens it until that task lands.
- Scenario `ui_record_window` (DS1, pregen party 1): opens the record on PC 3, checks that its base stats are DSPG13's CRE values (STR 13, DEX 17, CON 12, INT 11, WIS 15, CHR 10, saves 10/14/12/16/15, levels 2/2, XP 3000, HP 11, class 15) and that every shown value equals the PC's stat; a real press of Next moves record and selection to PC 4 (DSPG14, psionicist: PSPs 49/49, three powers, thief skills none); a real press of Close closes it. Passes (dummy and `--video hidden`); the shots show the stone window, the yellow name and the gold-rimmed buttons.
- Not checked: DS2 (proposed [ui-record-window-ds2](/tasks/ui-record-window-ds2.md)).
