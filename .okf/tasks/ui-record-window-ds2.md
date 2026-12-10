---
type: task
title: 'UI mix: character record window on DS2'
description: 'Run and check DSRecord on DS2: its pregens, races, classes, psionics and stone art (BMP 12003 seam).'
status: draft
task_state: proposed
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
