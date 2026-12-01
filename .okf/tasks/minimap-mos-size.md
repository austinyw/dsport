---
type: task
title: 'Minimap MOS size'
description: 'The minimap MOS files take 123 MB (about 2000x1500 px each, 1x DS scale).'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/build-size.md]
touches: [tools/rgn2area.py, tools/plain/areasrc.py]
tags: [build]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T15:00:00Z
---

# Minimap MOS size

## Goal
Check what size the map window really shows the minimap at (GemRB scales by the MOS/area ratio) and write the minimap smaller if the window never shows it at full size (rgn2area writes it at 1x DS resolution, a third of the area).

Result (2026-12-01): GemRB does not scale the MOS at all; it blits it centred and clipped in the 672x582 map control, so only the middle of each minimap showed. Stage B now shrinks the minimap to fit the control: MOS 122.6 -> 14.3 MB raw (13.3 -> 3.0 MB in the BIFCs), whole area visible, markers aligned (scenario `map_window`). Details in [IE binary formats](/conversion/ie-binary-formats.md).

## Context
- [IE binary formats](/conversion/ie-binary-formats.md), section "TIS tile dedupe" (sizes measured 2026-11-27).

## Done when
MOS total measured before and after; the map window still shows the minimap and the party markers line up (harness shot).

## Depends on
- [Build size](/tasks/build-size.md)
