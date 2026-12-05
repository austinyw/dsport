---
type: task
title: 'Dialog continue button: Dark Sun art'
description: 'Replace the demo continue/end dialog button with art in the Dark Sun style.'
status: draft
task_state: in-progress
priority: 6
size: S
depends_on: []
touches: [tools/dialogui.py, gemrb/GUIScripts/darksun/DSDialogUI.py]
tags: [dialog, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T21:00:00Z
---

# Dialog continue button: Dark Sun art

## Goal
User (2026-11-27): "we'll eventually replace the continue button". It is still the GemRB demo's art (GUIW window 9), placed inside the DS panel by DSDialogUI ([Dialog continue window](/engine/dialog-continue-window.md)).

## Approach
DS has no button of this kind (it pages on a click or key): build one from DS UI art (RESOURCE.GFF BMP/BUTN, written by tools/dialogui.py), or use a text-only label on the panel.

## Done when
A `click_look` shot shows the new button; all scenarios pass.

## Depends on
- Nothing.

## Result (2026-12-05)
`tools/dialogui.py` `continue_button` writes `DSDLGBTN.bam` (stone button face, BMP 5016 / DS2 19003, nine-sliced at scale 2 to 196x44; up/pressed/disabled frames); `DSDialogUI._place` applies it with `SetSprites` and resizes the button around the old centre. `click_look` `statue_look` shows it. Suites: DS1 136/136; DS2 17/18, `ds2_journal_end` fails on main too (receipt 2026-12-05 05:57, head 17a71fb), tracked in [ds2-journal-end-trace-mismatch](/tasks/ds2-journal-end-trace-mismatch.md). See [Dialog continue window](/engine/dialog-continue-window.md).

Opened (user, 2026-12-05): no more "later" tasks; can use the art from [art-ui-panels](/tasks/art-ui-panels.md) if it lands first.
