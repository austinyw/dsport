---
type: task
title: 'Door records per region'
description: 'A tool that lists every DS1 door (leaves, state, size, cells, closed/open frames) for the area converter.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/doors.py, .okf/reference/dark-sun-data-formats.md]
tags: [areas, doors]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T00:00:00Z
sources:
  - id: exe-ref
    resource: ref/yuan-ti/.github/instructions/dsun-exe-reference.md
    title: 'DSUN.EXE reference, Doors (6BB8:0B33, 0D13, 0FF8)'
---

# Door records per region

## Goal
Result (2026-11-26): done. `tools/doors.py` (`region_doors(game, region)` → `Door` list; `--list`) finds 166 doors, one toggle door (2059); findings in [Dark Sun data formats](/reference/dark-sun-data-formats.md) (Doors).

`tools/doors.py` gives, per region, a list of door objects that rgn2area and the translator share: oid, ETAB position, mirror, the other leaf, state bits (+0x0F: 1 closed, 2 locked, 4 stuck, 8 secret), size (+0x0E: 0-9 extra cells east, 10+ = n-10 south), blocked cells, and the BMP frames for closed and open.

## Context
- A door is an ETAB object whose OJFF number is 0x46A-0x49C or 0x803-0x898 (166 in DS1, regions 1C 1D 1E 26 27 28 29 2A 2C). The other leaf of a double door is the OJFF number one up (odd oid) or one down (even), if it is placed in the same region.
- State and size are `flags` and `charges` in `extract/ds1/records/item_records.json` (RDFF +0x0F, +0x0E).
- SCMD slot 1 is closed, 2 opening (ends open), 3 closing. Some doors (arena gate 2059, SCMD 160) have frame 1 in every slot and are worked with REQUEST 5 (TOGGLE_STATE, header byte 0x44 sequence) instead.
- Closed blocks the door's cells (GMAP 0xC0); open frees them except the hinge (first cell, if the cell before it is free or the door is longer than one cell). Map files block only the hinge.

## Approach
Survey script prototype: scratchpad `door_survey.py` (session 2026-11-26). Frame per state = last frame of the slot 2 (open) / slot 3 (closed) sequence; for toggle-state doors, slot 0 vs. the 0x44 sequence's last frame. Hot spot per frame from the SCMD record when set.

## Done when
`tools/doors.py --list 2A` prints the three arena doors with cells and frames; findings recorded in the data-formats reference.

## Depends on
- Nothing.
