---
type: task
title: 'DS1 translation gap: ATTACK/INLOS/LOOK/USE triggers on objects placed in no region (16 sites)'
description: 'What is left of the "no GemRB event for this trigger on a area" group after item USE got the inventory [Use] button.'
status: draft
task_state: proposed
priority: 5
size: S
parent: gap-area-object-triggers
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# DS1 gap: triggers on unplaced objects

**Opened (agent, 2026-12-12):** from [gap-area-object-triggers](/tasks/gap-area-object-triggers.md), which mapped USE of an item (inventory Use) and left these. Justification: they are the rest of that TODO group; each is a handler that never runs in the port.

## Context
- Objects with handlers registered in a region's MAS but placed in no region (`etab`) and not an actor when translated, so bafbuild hosts them on the area, where `dispatch_guard` has no event (`object_points` / `object_boxes` find nothing):
  - ATTACK 9: 20 (D1RG02, GPL96@0x0739), 273/274/275 (D1RG0A, GPL 62), 271/272/258 (D1RG2A, GPL62@0x0d77), 144/254 (D1RG1E, GPL200@0x02b8), 142 (D1RG28, GPL114@0x0af4), 270 (D1RG2B, GPL104@0x0869), item 30029 (D1RG2B, GPL66@0x15ea: attacking the genie bottle?).
  - INLOS 4: 145, 254 (D1RG1E), 142 (D1RG28, two sites).
  - LOOK: 2297 (D1RG05, GPL86@0x007b; also MAS 30/39).
  - USE of non-items: 1337 (D1RG28, GPL124@0x0ded), 1211/1212/1219/1222/1223 (D1RG29, GPL8@0x0b18).
- After the parent: 16 sites in the group (`todo_summary.py ds1 --top 200`), was 27.
- Most creatures are probably CLONEd into the region by a story script later (check `CLONE(name(-N)` in the GPL listings, `extract/ds1/gpl`): if the clone is translated, the handler should be hosted on the CRE (`DS<oid>`) instead of the area (`creature_actors()` / the redo pass).

## Approach
1. Per object: find how it enters the region (CLONE, TRANSFORM, another region's placement).
2. Host the handler where the object ends up; record the rest.

## Done when
The group (`tools/todo_summary.py ds1`, "object N: no GemRB event for this trigger on a area") shrinks, with a scenario for the most common form.
