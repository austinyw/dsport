---
type: task
title: 'Check which DS1 sprites decode upside down'
description: 'The 15-frame creature sprites (party figures, SCMD-2 NPCs) decode head-down with dsimg and are now flipped in sprites.creature_bam; scenery decodes upright. Single-image NPCs (static_bam), effects (effect_bam) and doors were not checked.'
status: draft
task_state: open
priority: 4
size: S
depends_on: [/tasks/pc-animation.md]
touches: [tools/sprites.py, tools/dsimg.py]
tags: [animation, creatures, images]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Check which DS1 sprites decode upside down

## Goal
Every converted sprite is drawn upright, and the rule that decides it is written down.

## Context
- Found in [pc-animation](/tasks/pc-animation.md): `dsimg._rle` (rows "stored bottom-up") gives upright scenery (a palm tree, chests, arches in SEGOBJEX BMP), but the party figures (BMP 2053-2099) and SCMD-2 creatures (e.g. BMP 195) come out head-down: the walk frames' striding legs are at the top. `sprites.creature_bam` now flips them vertically. Until then every animated NPC in the port was drawn upside down.
- DS1 portraits, the start-menu ICONs and CINE BMP 3 are flipped too (`portraits.py`, `startui.py`), so orientation is not a property of the RLE codec alone. The frame header byte at +4 is not a flip flag (values 0-0x17, mostly 0). `ref/opends/docs/reference/cinematics-ds1.md` mentions a blit-path flag (bit 1 = bottom-up rows) passed by the caller: find which caller passes it for which objects (dsun-exe-reference, the object draw path).
- Unchecked: single-image NPCs (`sprites.static_bam`, "most DS1 NPCs"), effects (`effect_bam`, e.g. the teleport flash 8304) and door leaves (`doors.py`).

## Done when
A contact sheet of every static NPC and effect shows them upright (flip the ones that are not, by the rule found); the rule is in [region conversion results](/conversion/region-conversion-results.md); all scenarios pass.
