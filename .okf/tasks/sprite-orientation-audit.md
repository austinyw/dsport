---
type: task
title: 'Check which DS1 sprites decode upside down'
description: 'The 15-frame creature sprites (party figures, SCMD-2 NPCs) decode head-down with dsimg and are now flipped in sprites.creature_bam; scenery decodes upright. Single-image NPCs (static_bam), effects (effect_bam) and doors were not checked.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/pc-animation.md]
touches: [tools/sprites.py, tools/dsimg.py, tools/region.py, tools/doors.py, tools/items.py, tools/actors.py, tools/sprite_sheet.py]
tags: [animation, creatures, images]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Check which DS1 sprites decode upside down

## Goal
Every converted sprite is drawn upright, and the rule that decides it is written down.

**Result (2026-12-02):** every SEGOBJEX object BMP (scenery included, not only creatures) stores its RLE rows top-down; all object consumers now decode with `dsimg.decode_object` (sprites, region background scenery, doors, item ground icons, effects). No data field marks it (frame header, span records, OJFF flags, SCMD flags compared); the rule comes from `tools/sprite_sheet.py` contact sheets and matches OpenDS region-render. Also fixed: the OJFF anchor was read at +0 (flags) instead of +2/+4 in actors.py, sprites.effect_bam and region.py. Sheet of all 74 static actors and 7 effects: `work/sprite-orientation-audit.png` (main checkout). Rule: [region conversion results](/conversion/region-conversion-results.md). The anchor fix moved object boxes, so two scenarios' clicks moved with them: `pickup_pile` (El's Ring pile now at x 3189) and `usewith_infopoint` (the well's box is now y 3969-4137; a click at (3297, 4053) in its middle did nothing while (3297, 4120) works; cause not found, the use point (3304, 3882) is on walkable cells and a "roomy use point" variant of `bafbuild.use_point` did not change it).

## Context
- Found in [pc-animation](/tasks/pc-animation.md): `dsimg._rle` (rows "stored bottom-up") gives upright scenery (a palm tree, chests, arches in SEGOBJEX BMP), but the party figures (BMP 2053-2099) and SCMD-2 creatures (e.g. BMP 195) come out head-down: the walk frames' striding legs are at the top. `sprites.creature_bam` now flips them vertically. Until then every animated NPC in the port was drawn upside down.
- DS1 portraits, the start-menu ICONs and CINE BMP 3 are flipped too (`portraits.py`, `startui.py`), so orientation is not a property of the RLE codec alone. The frame header byte at +4 is not a flip flag (values 0-0x17, mostly 0). `ref/opends/docs/reference/cinematics-ds1.md` mentions a blit-path flag (bit 1 = bottom-up rows) passed by the caller: find which caller passes it for which objects (dsun-exe-reference, the object draw path).
- Unchecked: single-image NPCs (`sprites.static_bam`, "most DS1 NPCs"), effects (`effect_bam`, e.g. the teleport flash 8304) and door leaves (`doors.py`).

## Done when
A contact sheet of every static NPC and effect shows them upright (flip the ones that are not, by the rule found); the rule is in [region conversion results](/conversion/region-conversion-results.md); all scenarios pass.
