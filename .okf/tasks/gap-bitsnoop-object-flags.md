---
type: task
title: 'DS1 gap: BITSNOOP on object flag words (15 sites left)'
description: 'BITSNOOP on obj_special(0x27|0x28).0 (door closed bit of a computed object) and obj_special(0x26).71.35-37 / .17 with mask 512, still assumed true.'
status: draft
task_state: done
verify: [door_state_dialog, skill_lockpick, use_toggle, set_door]
parent: gap-cond-bitsnoop
priority: 5
size: S
depends_on: []
touches: [tools/translate/core.py]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1 gap: BITSNOOP on object flag words

**Opened (agent, 2026-12-10)** from [gap-cond-bitsnoop](/tasks/gap-cond-bitsnoop.md), which mapped the variable forms (53 -> 15 sites).

**Justification:** these 15 conditions are still assumed true: GPL 74's lever checks (`obj_special(0x28).0, 1` after `RANGE(gname[5], NUMTONAME(gnum[59]))`) open or close a door whatever its state, and GPL 114/138's `obj_special(0x27).0, 1` talk-handler tests always take the "closed" branch.

## Approach
1. GPL 74@0x0621/0x0659: `gnum[59]` holds an object id; check whether it only takes a few constant values (doors) and fork on them (`Global("GN059",..)` + `OpenState`).
2. GPL 114@0x0769/0x0837, 138@0x046d: find what gname[7] is in those handlers (owner a door or a container?) and map to `OpenState` / container state if it is.
3. `obj_special(0x26).71.35-37` and `.17` with 512 (GPL 210, 119): read the field in yuan-ti `dsun-exe-reference.md`; map or record as not expressible.

## Done when
The BITSNOOP group in `tools/todo_summary.py ds1` shrinks or each remaining site has a recorded reason.

## Result (agent, 2026-12-11)
**Result:** DS1 BITSNOOP sites 15 -> 8 (`todo_summary.py ds1`: 1,348 -> 1,344 sites; 7 fixed, 3 newly reached sites in the now-separate open-door branches: 138@0x0563/0x0573, 114@0x08bd). Fixed: GPL 74@0x0621/0x0659 (gname[8] from `RANGE(gname[5], NUMTONAME(gnum[59]))` once gnum[59] holds a known `NAMETONUM`; dialogs find the door through `core.DIALOG_DOOR`), 114@0x0769/0x0837 and GPL10@0x007e (the handler owner `('id', oid)`), 119@0x0e7a, 138@0x046d (gname[7] = Myself of a USE dialog: `core.USE_HOSTS`, both leaves map to one door). Scenario `door_state_dialog` (`harness.py --prove`: main FAIL 3/6, this build PASS 6/6): G1380362 offers the lock-pick on the closed door and "jammed open, loosen it?" on the open one (before: the lock-pick again).
Remaining 8, with reasons: GPL 187@0x0342/0x03af/0x03d9/0x20f7 `BITSNOOP(gnum[11x], lnum[1])`: lnum[1] is set per speaker by `COMPARE(obj_special(0x27).72)` in the shared dialog G1870250, unknown to the translator -> [gap-shared-dialog-speaker-compare](/tasks/gap-shared-dialog-speaker-compare.md). GPL 210@0x0609/0x0619/0x062f/0x0645: `.17` on the combat record and the byte class codes `.71.35-37` tested with 512 (yuan-ti field table: character +0x21-0x23), which cannot pass in DSUN.EXE; mapping the ranger intent is a rules decision -> [gap-ranger-tracking-award](/tasks/gap-ranger-tracking-award.md).