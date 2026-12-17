---
type: task
title: 'Palette cycles in DS1 creature sprites'
description: 'DS1 creature BAMs (TYPE 21) cycle no palette range; check which creature frames use cycling colours (224-239, 240-248, 1-15) and whether that explains the region 07 capture.'
status: draft
task_state: proposed
parent: actor-sprite-region-cycles
priority: 8
size: M
touches: [tools/sprites.py, tools/actors.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T20:00:00Z
---

# Palette cycles in DS1 creature sprites

## Goal
Find out whether DS1 creature sprites (SCMD animations, `sprites.creature_bam`) carry pixels in the cycling ranges, and if they do, cycle them like the background and static actors do.

## Context
- [actor-sprite-region-cycles](/tasks/actor-sprite-region-cycles.md) made static actors cycle their region's ranges (`sprites.palette_cycle`). It found no placed static sprite with 224-239 pixels in region 07, whose capture (`ref/captures/ds1-gog-2026-12-04/dsun_026.png`/`027`) shows 16 cycling indexes on screen while only 4 background tiles use 224-239. Region 07's four actor candidates are creatures (OJFF 78, 191, 192, 264), and only their frame 0 was checked (no 224-239 pixels there).
- Justification: the region 07 gap is still unexplained; creatures are the remaining sprites there. If no creature frame uses a cycling range, the capture's indexes come from somewhere else (the UI, or a capture-time palette effect), and this task ends with that finding.
- A creature frame already changes per animation step, so cycling would multiply frames (each animation frame times the loop) or need the ranges kept still; weigh BAM size before building.

## Done when
A count of creature frames per cycling range is in this file, and either creature BAMs cycle those ranges (with a harness shot pair) or the reason they need not is written here.
