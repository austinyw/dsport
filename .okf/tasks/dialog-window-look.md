---
type: task
title: 'Dialog window: Dark Sun look'
description: 'Compare dsun_dialogue.png with bg1_dialogue.jpg and make the GemRB dialog window look as close to the Dark Sun one as GemRB allows.'
status: draft
task_state: done
priority: 3
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun/DSDialogUI.py, gemrb/GUIScripts/darksun/]
tags: [ui, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T05:00:00Z
---

# Dialog window: Dark Sun look

## Goal
User request (2026-11-26): the dialog window should look close to Dark Sun's. Reference pictures in the dsport root: `dsun_dialogue.png` (Dark Sun) and `bg1_dialogue.jpg` (the IE/GemRB style).

**Result (2026-11-27):** the message window is a full-width DS stone panel (BMP 3007, nine-sliced by tools/dialogui.py) that grows from 156 to 300 px while a dialog is open, with DS orange text and replies and yellow reply numbers/hover; the continue button sits inside the panel. `big_dialog` shot `cragg` now shows all five replies. What GemRB cannot match (one TextArea, so no two panels or "WHAT DO YOU SAY?"; the hardcoded "Name - " prefix) is listed in [Dialog continue window](/engine/dialog-continue-window.md).

## Approach
- Compare the two: layout (portrait, text box, reply list), frame art, fonts, colours, where the window sits.
- List what GemRB can do: CHU window/control layout, MOS/BAM frame art, fonts, TextArea colours, Python placement in `DSDialogUI.py`. Record what it cannot do (e.g. engine-drawn parts) in [Creature dialogue](/gameplay/creature-dialogue.md) or a new UI concept.
- Build the closest match from the DS art where the art is extracted, placeholders otherwise.

## Done when
A harness screenshot of an open dialog (e.g. `click_look`) sits next to `dsun_dialogue.png` and the differences left are written down; all scenarios pass.

## Depends on
- Nothing.
