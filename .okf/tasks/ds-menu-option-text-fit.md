---
type: task
title: 'Menus: option box text not centred; long labels wrap and are cut off'
description: 'Option box labels are off-centre, and a label long enough to wrap is cut off; in character creation, a multiclass choice gains a ">" after it is picked, which makes it overflow.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# Menus: option box text not centred; long labels wrap and are cut off

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"the text, possibly because of the above two, doesn't appear centered. if long enough, it loops onto a newline and is then cut off (multiclassing after clicking a selection button adds a > which causes it to overflow)"

## Do
- Centre labels in the box's inner area (after [ds-menu-option-box-borders](/tasks/ds-menu-option-box-borders.md) and [ds-menu-option-triangle](/tasks/ds-menu-option-triangle.md), the box geometry may change).
- No label may wrap: fit it (shorter text, smaller font, or a wider box), and show the selected state some other way than appending ">" if that is what overflows. List every label that did not fit (all multiclass combinations of both games).

## Done when
- Every chargen and menu label fits on one line, centred (checked by a harness or script that measures each label against its box), in both games; screenshots of the longest multiclass label selected and unselected.
