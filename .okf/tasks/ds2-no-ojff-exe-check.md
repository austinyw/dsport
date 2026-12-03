---
type: task
title: 'DS2: what DSUN does for CLONE/TRANSFORM/PLACE_OBJECT of an id with no OJFF'
description: 'Read DS2 DSUN.EXE (gpl_handler_clone, TRANSFORM/PLACE_OBJECT requests) for an object id with no OJFF; then make the translator match (TRANSFORM to a missing target currently destroys the source).'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/ds2-creature-spells.md, /tasks/ds2-missing-ojff.md]
touches: [tools/translate/actions.py]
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
