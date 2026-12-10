---
type: task
title: 'DS2: what DSUN does for CLONE/TRANSFORM/PLACE_OBJECT of an id with no OJFF'
description: 'Read DS2 DSUN.EXE (gpl_handler_clone, TRANSFORM/PLACE_OBJECT requests) for an object id with no OJFF; then make the translator match (TRANSFORM to a missing target currently destroys the source).'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/ds2-creature-spells.md, /tasks/ds2-missing-ojff.md]
touches: [.okf/tasks/ds2-missing-ojff.md, .okf/reference/dark-sun-data-formats.md, .okf/project/pitfalls.md]
verify_none: 'EXE reading only: DSUN already behaves like the translation, so no tool, game or scenario change'
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: CLONE/TRANSFORM/PLACE_OBJECT of an id with no OJFF

**Opened (agent, 2026-12-03):** from [ds2-missing-ojff](/tasks/ds2-missing-ojff.md). Its findings table lists the 13 ids and the GPL offsets that name them. DS2's data has no OJFF, placement or sprite for any of them.

## Do
- Once a disassembler is allowed ([ds2-creature-spells](/tasks/ds2-creature-spells.md)), follow `gpl_handler_clone` (resident 0xd482, `ref/opends/tools/ovr-map/syms/ds2.toml`) and the REQUEST 9 (TRANSFORM) / 17 (PLACE_OBJECT) handlers to the OJFF lookup. Find out what happens on a miss: nothing, a fallback sprite, or an object with no sprite that still exists (GETXY, HUNT and RANGE could then find it).
- TRANSFORM (`tools/translate/actions.py`, REQUEST 9) writes `CreateCreatureObjectOffset` + `DestroySelf()`. If DSUN keeps the source when the target has no OJFF, skip the DestroySelf for these targets (1001, 1016, 2205, 3340). gpl001 @1038 uses GETXY(3340) right after the transform.
- Record the answer in ds2-missing-ojff's table.

## Result (2026-12-10)
No translator change was needed. DSUN.EXE also removes TRANSFORM's source and creates nothing for an id with no OJFF, which is what the translation already does (the build skips the missing CRE). The answer is recorded in [ds2-missing-ojff](/tasks/ds2-missing-ojff.md). The way to resolve far calls is in the data-formats reference ("Disassembling DSUN.EXE").

What the disassembly showed (ndisasm on GOG DS2 `DSUN.EXE`; `ovr-map.py --disasm 35/19/37`):
- Request jump table at seg 35 cs:0x6c7. Arm 9 (TRANSFORM) is cs:0x339 and arm 17 (PLACE_OBJECT) is cs:0x3fd.
- TRANSFORM worker, seg 35 cs:0x17b1: it first calls `0xf0:0x5bb` (file 0x275bb, remove world object) on the source, whatever the target. Then it calls `0xf0:0x121` (file 0x27121, create world object) for the target. Only when the create returns something other than -1 does it store the new object as OTHER (`0x2e8:0x363`).
- Create, file 0x27121: it calls the slot allocator at 0x27eff. The allocator calls `load_resource('OJFF', id)` (`0x28ff:0x4ab`, which returns 0 or -1). On a nonzero return it fills the 37-byte slot with 0xFF (0x28262) and returns -1, so the create returns -1. Nothing is created: no fallback sprite and no object without a sprite.
- CLONE: the resident handler 0xd482 calls 0xf279, which loops `count` times over stub `0x4702:0x43`. That stub is seg 19 entry cs:0x0bed, which calls create with `-id` and returns 0 on -1. So the clone count (ACCUM) stays 0 and OTHER keeps its old value.
- PLACE_OBJECT: stub `0x670:0x43` is seg 37 cs:0x1073. It creates a short-lived object, draws it and removes it (0x5bb). On -1 it skips all of that, so nothing is drawn.
- GETXY service, file 0x22ce6: it writes gname[1]/[2] only for a matching object, so `GETXY(3340)` leaves them as they were. The CLONE of 51 that follows (GPL 1@0x1061) is still a translator TODO and is filed as [ds2-clone-after-missing-getxy](/tasks/ds2-clone-after-missing-getxy.md).
- A difference that remains: after these TRANSFORMs the translator sets OTHER to `DS<id>` (an object that doesn't exist), but DSUN keeps the previous OTHER. One site reads it. After TRANSFORM 456 -> 2205, the CLONE of 444 at OTHER becomes `CreateCreatureObjectOffset("D1C00444","DS2205",[96.0])` (DS444.baf:101, D2RG3615.baf, S237E3B3.d, S23802E2.d, S238DA87.d). In GemRB the 444 copy therefore lands at the script's own position, but in DSUN it lands at the previous OTHER. This is filed with the 51 case in [ds2-clone-after-missing-getxy](/tasks/ds2-clone-after-missing-getxy.md).
