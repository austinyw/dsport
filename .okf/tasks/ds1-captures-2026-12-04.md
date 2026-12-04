---
type: task
title: 'DS1 captures 2026-12-04: palette and store-band checks'
description: 'Uses the user''s DOSBox captures to close sprite-palettes-ds-capture and store-window-ds1-band, and records what the 28 captures show.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [.okf/reference/ds1-captures.md, .okf/reference/index.md, .okf/tasks/sprite-palettes-ds-capture.md, .okf/tasks/store-window-ds1-band.md, .okf/tasks/sprite-palette-cycling.md, .okf/tasks/options-menu-display.md, .okf/tasks/ds1-starting-party-vs-captures.md]
tags: [ds1, captures]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1 captures 2026-12-04

**Result:** done. 28 captures copied to `ref/captures/ds1-gog-2026-12-04/` and listed in [DS1 screen captures](/reference/ds1-captures.md). The region 07 palette matches PAL 7 except the cycling range 224-248 ([sprite-palettes-ds-capture](/tasks/sprite-palettes-ds-capture.md) done, evidence added to [sprite-palette-cycling](/tasks/sprite-palette-cycling.md)); the sell screen's outer band is index 16 dark red as built ([store-window-ds1-band](/tasks/store-window-ds1-band.md) done). Filed [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md); the options panel captures are linked from [options-menu-display](/tasks/options-menu-display.md). Lesson: Ctrl+F5 works in the GOG copy (its own `capture\` folder); Windows HDR captures are useless for colours.
