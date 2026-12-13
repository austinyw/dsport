---
type: task
title: 'DS2 spells: Channel Stench is a fixed narrow cone (DS2.EXE template 67)'
description: 'The port makes Channel Stench 131 a 103-degree cone growing 40 a level; DS2.EXE gives a fixed 40 cone of about 23 degrees that leaves a 3-round cloud.'
status: draft
task_state: proposed
parent: ds2-area-template-trace
priority: 7
size: S
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2 spells: Channel Stench is a fixed narrow cone

**Opened (agent, 2026-12-12):** follow-up of [ds2-area-template-trace](/tasks/ds2-area-template-trace.md).

## Goal
Channel Stench 131 hits the cone DS2.EXE gives it.

## Justification
Its power record has area 40 and 0 per level, and template 67 (DS2.EXE file 0x47110 + 18 × 67) is a cone of width 2, length 5: half-angle atan(1/5), about 23 degrees in all, reaching 20 sixteenths (60 px). The port's `DS2_AREA[131] = ('C', 40)` grows 40 a level (it is not in `FIXED_CONES`) and spreads 103 degrees (`CONE_WIDTH`), so at level 5 it reaches 300 px over a far wider arc. The template's kind 0x83 is a cloud field (time: 3 dice of 1 side × 60 s = 3 rounds) that the port does not keep.

## Context
- `CONE_WIDTH` is one value for every cone PRO (0x224); a 23-degree cone needs its own PRO (a per-spell cone angle).
- The DS2 AI weighs Channel Stench 0 (DS2 casting AI), so this is the party's casting only.

## Done when
`spells.py --selftest` checks 131's size and angle against `ds2_template` and a DS2 scenario shows it missing a creature 45 degrees off the line of fire.
