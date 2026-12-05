---
type: task
title: 'Psionics: read the per-level range/area and save path of the DS1 power records'
description: 'Find the DS1 spell records for SPIN 139-172 in our DSUN.EXE (yuan-ti 3CB4 address does not line up) and read range/area per level, and trace whether a psionic-element power also rolls the save after the psionic defence.'
status: draft
task_state: proposed
priority: 4
size: S
parent: psionics-ds1-rules
depends_on: []
touches: [.okf/gameplay]
tags: [ds1, rules, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T14:00:00Z
---

# Psionics: read the per-level range/area and save path of the DS1 power records

**Opened (agent, 2026-12-05):** follow-up of [psionics-ds1-rules](/tasks/psionics-ds1-rules.md), its "Open points".

## Goal
Close the two open points of [DS1 psionics](/gameplay/psionics.md).

## Context
- `tools/spells.py` reads the range-per-level byte at `3CB4:0037 + 0x20 * (id - 1)` for six spells. Reading the full record (range word at -6, area at +2, area per level at +4, target at +5) for ids 139-172 with that layout gave values that do not match the catalogue (range 0, target 255), so the base or record start is off for these fields. The PSP tables in our exe are also 0x0F later than yuan-ti cites (`38D4:012B`, not `011C`).
- Psionic Blast's handler says "if not saved"; the psionic defence (`6698:0E68`) resists element-0x400 effects. Whether both apply is not traced.

## Do
- Locate the spell records by matching the catalogue's known values (Magic Missile range 720, Fireball area 80), then read range/area per level for 139-172 into the page's table.
- Trace `80F5:28F2` / the save path for the psionic attacks and write the answer into the page.

## Done when
The page's "Open points" section is gone, each number with its source, and `okf:validate` passes.
