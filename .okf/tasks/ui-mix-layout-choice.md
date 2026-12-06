---
type: task
title: 'UI mix: choose the in-game screen layout (mockup A, B or C)'
description: 'Pick one of the three 1920x1080 layout mockups from ui-mix-layout (BG2 columns, DS1 open screen, bottom console), or a mix of them; the UI-mix tasks build to the choice.'
status: draft
task_state: done
parent: ui-mix-layout
priority: 4
size: XS
depends_on: [/tasks/ui-mix-layout.md]
touches: [.okf/ideas/ui-mix.md]
tags: [ui, design, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T06:00:00Z
---

# UI mix: choose the in-game screen layout

## Question for the user
Which layout should the port's in-game screen use? Open the three mockups (all DS1 art, 1920x1080):
- **A, BG2 columns**: `D:\Downloads\gemrb\dsport\build\ui-mix\ui-mix-a-bg2-columns.png`. Menu column left, portraits right, log + action bar along the bottom (play area 1650x850).
- **B, DS1 open screen**: `D:\Downloads\gemrb\dsport\build\ui-mix\ui-mix-b-ds1-open.png`. Full-screen area with floating panels: DS1's menu button top left, portraits down the left, DS1's status box top right, small log and one-row action bar at the bottom.
- **C, bottom console**: `D:\Downloads\gemrb\dsport\build\ui-mix\ui-mix-c-bottom-console.png`. One stone console along the bottom with menu buttons, log, action bar and portraits (play area 1920x830).

A mix is fine too (e.g. C's console with B's status box). Details and the icon choices: [UI mix](/ideas/ui-mix.md#layout-mockups-task-ui-mix-layout-2026-12-06). Regenerate with `tools/uimix_mockups.py <out dir>` after a change.

## Done when
The choice is written into the idea page's "Layout mockups" section, and the UI-mix tasks ([ui-portrait-column](/tasks/ui-portrait-column.md), [ui-action-bar](/tasks/ui-action-bar.md), [ui-menu-buttons](/tasks/ui-menu-buttons.md)) name it in their Goal.

## Result (user, 2026-12-06)
**A, BG2 columns.** Written into the idea page's "Layout mockups" section and the Goal of ui-portrait-column, ui-action-bar and ui-menu-buttons.
