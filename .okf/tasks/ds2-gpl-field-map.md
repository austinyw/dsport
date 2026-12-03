---
type: task
title: 'DS2 build: map DS2 GPL object field numbers before translating field reads'
description: 'translate.core reads object fields by DS1 GPLX numbers (23-28 abilities, 72 id, 73 status, 74 allegiance, 75 mind). DS2 numbers its fields differently (OBJEX FNFO 2), so DS2 reads of 25/26/27/29 may be translated as DS1 ability tests.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: map DS2 GPL object field numbers

**Opened (agent, 2026-12-03):** follow-up of [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md).

**Result (2026-12-03):** DS2's field table (OBJEX FNFO 1-3) is in [DS2 field map](/reference/ds2-field-map.md).
`core.fpath` reads every field path; a DS2 build maps id 0, Str..Cha 26-31, name 34 and sex 15.42/42 to their DS1
fields and refuses the rest. DS2's `.25` is the combat flags byte (it had become a Con test, 54 PC reads), `.26 > 21`
had been an Int test. DS2 Stage A: `G016005A` (GPL 16) now reads `IF ~Gender(LastTalkedToBy,2)~ ... SAY
"<CHARNAME> examines the wall"`; 426 strings print `<CHARNAME>`; `.25` tests are TODOs (`todo_rgn01.txt`,
GPL 31). DS1 output is unchanged by construction (fpath returns the path as is). Remaining codes (status, race,
class bits, allegiance, SEARCH): [ds2-field-codes](/tasks/ds2-field-codes.md).

## Found
- A scan of every DS2 GPL/MAS chunk (gplir.decode with gpl.field_types) counts these object field paths:
  34 (553), 0 (489), 25 (383), 7 (204), 15.42 (135), 33 (68), 77 (60), 15.40 (60), 32 (54), 22 (34), 26 (33),
  8 (22), 31 (18), 15.41 (15), 41 (11), 10 (10), 13 (9), 27 (9), 29 (9), 3, 42, 15.50-55, 15.37, 30, 19, 15.44, 15.76.
  No DS2 read uses 72-75, so DS1's id/status/allegiance/mind mappings never fire on DS2.
- But `core` maps DS1's 23-28 to Str..Cha (`ABILITY_STAT`, ref/opends `gplx-field-map.md`); DS2's 25, 26, 27
  (425 reads) would become ability tests if DS2's numbering differs. ref/opends has no DS2 field map yet.

## Do
- Work out DS2's field numbering (OBJEX.GFF FNFO 2 entries, the DS2 EXE's field accessor) and record it in a
  reference concept next to `gplx-field-map.md`.
- Make `core`'s field constants game-aware (`ctx.game`, as `actions.allegiance_ea`), or refuse DS1 field
  meanings in a DS2 build until mapped.

## Done when
The DS2 build's translated field reads use DS2's field meanings (or are reported untranslatable), checked on one
DS2 dialog that reads field 25 or 34.

**Note (agent, 2026-12-03, ds2-teleport-regions):** DS2 field 32 looks like the walker's facing (0-7): move-box handlers test `obj_special(0x25).32` against direction sets (GPL 268@0x138 `== 5/6/7`, GPL 81@0x52a `< 1 || > 3`, GPL 137@0x0cd9 `> 4` on the Tyr west gate) and GPL 23@0xb sets `obj_special(0x26).32 = RAND(2) + 3`. Untranslated, it blocks the D2RG32 west-gate exit's body. GemRB has no direction trigger (only IsFacingObject / IsFacingSavedRotation).
