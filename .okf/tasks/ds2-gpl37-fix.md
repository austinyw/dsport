---
type: task
title: 'DS2 GPL 37 bytecode fix'
description: 'Patch the one bad operand byte in DS2 GPL 37 so its after-talk state save runs.'
status: draft
task_state: done
priority: 3
size: S
depends_on: [/tasks/ds2-gpl-disassembly.md]
touches: [tools/gpl.py, tools/gplir.py, tools/translate/core.py, tools/translate/driver.py]
tags: [ds2, gpl]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T12:00:00Z
---

# DS2 GPL 37 bytecode fix

## Goal
DS2 GPL 37 (the village peacekeeper's talk) decodes and runs to its end: the shipped byte at 0xD38 is 0xB3 where an object reference needs 0xB1, so the original game aborts the talk before saving the NPC's state.

Result (2026-11-27): byte 0xD38 B3 -> B1 via `gpl.PATCHES`; DS2 350/350, DS1 250/250 unchanged, --all 45/45.

## Context
- [GPL script translation](/translation/gpl-script-translation.md): field types, known aborts.
- Field 25 of `obj_special(0x27)` (the talked-to NPC) is a per-NPC bitfield used by 63 DS2 scripts; bits 0 and 1 hold the NPC's copy of the shared topic flags gflag[31] and gflag[93]. GPL 37 loads them at 0xA44 (bit set: flag = 1); its broken tail is the save.

## Approach
A byte patch applied wherever chunk bytes are read (`gpl.chunk`), only when the surrounding bytes match, so DS1 and any other data are untouched.

## Done when
DS2 disassembly report: 350 clean, 0 known aborts; DS1 unchanged; scenarios pass.

## Depends on
- [DS2 GPL disassembly](/tasks/ds2-gpl-disassembly.md)
