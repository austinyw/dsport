---
type: task
title: 'DS2: move-box facing tests the box shape cannot decide'
description: 'bafbuild.walk_in_facing turns the walker-facing test (DS2 field 32) constant when a move box''s shape fixes the walking direction; about 40 tests in squarish boxes or mid-map strips (GPL 142, 313, 94, 87, 218, 79, 310, ...) stay TODO "walker facing". Check which matter and find a runtime test for them.'
status: draft
task_state: open
priority: 4
size: M
depends_on: [/tasks/ds2-region-reachability.md]
touches: [tools/translate/bafbuild.py, tools/translate/core.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: move-box facing tests the box shape cannot decide

**Opened (agent, 2026-12-03):** from [ds2-region-reachability](/tasks/ds2-region-reachability.md). DS2 move-box handlers test the walker's facing, `obj_special(0x25).32` (0-7 clockwise from north; core.F_DS2_FACING). GemRB has no trigger for an actor's orientation (only IsFacingObject and IsFacingSavedRotation, which compares with the IE_SAVEDFACE stat). bafbuild.walk_in_facing stands in the directions a party can walk into the box (a wide strip: N/S, a tall one: E/W, at a map edge: toward the edge); a test that holds for all or none of them is constant. Left as `walker facing` TODOs in the DS2 Stage A output (count per handler, `grep -rh "walker facing" work/ds2/src/baf`): GPL 142@0x0362/0x0383 (`< 4` / `> 4`, 5 each), 313@0x00e0/0x00ee/0x01d1, 94@0x0616, 87@0x122e, 218@0x0a1d, 79@0x05ec/0x0663/0x071b, 310@0x0018.

## Do
- For each: what the box does with and without the test (a one-way door? a "you see ..." message only on entry?), and whether any blocks travel.
- If one does: a runtime facing test, e.g. a mid-map strip compares the walker's position with the box's centre line on entry (where it came from), or an action that saves the orientation (IE_SAVEDFACE) before `IsFacingSavedRotation`.

## Done when
Every remaining facing TODO is translated or listed here as harmless.

**Note (2026-12-07, from [ds2-rg39-passage-facing](/tasks/ds2-rg39-passage-facing.md)):**
- A runtime test now exists. gemrb-facts records `IsRotation(O,I)` (GemRB orientation 0 south, 4 west, 8 north,
  12 east), which `tools/gen_ids.py` adds as 0x40E8. A facing test on the walker could become
  `IsRotation(LastTrigger, ...)` ORs, but check that `LastTrigger` is the walker in a region script.
- GPL 269@0x01b4 (D2RG39 passage) was missing from the list above.
- Narrowing by the search map was tried and rejected: it dropped the D2RG34 ambush (GPL 313).
- The current count is 50 walker-facing TODOs.
