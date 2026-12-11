---
type: task
title: 'UI mix: character record window on DS2'
description: 'Run and check DSRecord on DS2: its pregens, races, classes, psionics and stone art (BMP 12003 seam).'
status: draft
task_state: done
verify: [ui_record_window_ds2, ui_record_window]
parent: ui-record-window
priority: 7
size: S
depends_on: [/tasks/ui-record-window.md]
touches: [gemrb/GUIScripts/darksun/DSRecord.py, tests/scenarios/ui_record_window_ds2.json]
tags: [ui, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:20:00Z
---

# UI mix: character record window on DS2

## Goal
The character record (`darksun/DSRecord.py`, task [ui-record-window](/tasks/ui-record-window.md)) shows correct DS2 stats in DS2's art.

## Justification
`ui_record_window` runs on DS1 only; DS2 has its own pregen roster, tables and psionics, and its stone panel shows a seam ([UI mix](/ideas/ui-mix.md), "Limit"). Nobody has opened the record on DS2.

## Do
- A DS2 scenario that opens the record on a DS2 pregen and checks the shown values against its CRE; a shot.
- Fix whatever DS2 lacks (a table column, a race or class name, PSPs).

## Done when
The DS2 scenario passes and its shot shows the DS2 look.

## Result
Done 2026-12-10. DSRecord needed no DS2 table, race, class, kit or psionics fix: on DS2's default party (D2RG32) every PC shows the original's VIEW CHARACTER values (ds2-captures.md set of 2026-12-04: race, alignment, Preserver 6 / Thief 7 / Psionicist 6, Cleric 7, Fighter 6 / Druid 6, Gladiator 7, abilities, XP, HP incl. Thy'rokh's 47/72, PSPs 96/31/33/27, AC 4/2/0/5) and the CRE's saves, proficiencies, thief skills and powers (18/5/5/5). One layout bug: Ar'Anda's 18 powers wrap to six lines and the 7-row psionics label (y 416, h 154) ran under the buttons (y 562), so Close covered the last line; the right column is now profs 5 rows, skills 6, psionics 10 (ends at 548). Scenario `ui_record_window_ds2` (prove: main FAIL on that layout check, branch PASS); shots `ui_record_window_ds2`, `_pc2` show the DS2 stone with the known BMP 12003 seams (follow-up `ds2-stone-seam`).
