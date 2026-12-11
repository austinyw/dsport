---
type: task
title: 'DS2: CLONEs placed by an object that a missing-OJFF TRANSFORM never made (51 via GETXY(3340), 444 via OTHER = 2205)'
description: 'DS560.baf keeps a TODO for CLONE(51, 1, gname[1], gname[2]+2). In DSUN.EXE, GETXY(3340) leaves the event cell in gname[1]/[2], so the clone appears near that cell. Translate it that way.'
status: draft
task_state: done
verify: [ds2_clone_after_missing_getxy]
priority: 6
size: S
parent: ds2-no-ojff-exe-check
depends_on: []
touches: [tools/translate/actions.py]
tags: [ds2, translation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS2: CLONE of 51 after GETXY(3340), which matches nothing

**Opened (agent, 2026-12-10):** from [ds2-no-ojff-exe-check](/tasks/ds2-no-ojff-exe-check.md).

`work/ds2/src/baf/DS560.baf` (the CREATE_ATTACK_TRIGGER handler of object 560, GPL 1@0x1038, region 42) first transforms 560 into 3340. Then it calls `GETXY(3340)` and `CLONE(name(-51), 1, gname[1], gname[2]+2, 6, 0)`. The translator leaves the CLONE as a TODO ("creature placed at a computed cell"). The lines after it (ChangeEnemyAlly, Attack(Player1) on DS51) still run, but no new 51 is created.

From DSUN.EXE (ds2-no-ojff-exe-check): 3340 has no OJFF, so the TRANSFORM creates nothing. The GETXY service (resident 0x22ce6) writes gname[1]/[2] only when it finds the object, so here they keep the value they had when the handler started.

## Do
- Find out what gname[1]/[2] hold when an attack-trigger handler starts. [gap-cond-event-cell-region](/tasks/gap-cond-event-cell-region.md) says DSUN sets them to the acting member's cell for other events. Check this for attacks.
- Translate the CLONE at that cell (for example CreateCreatureObjectOffset on the attacker, offset 2 cells in y), or at 560's cell if the EXE says so. Add a DS2 scenario that attacks 560 and finds a new DS51.

- Second site, the same kind of problem: after TRANSFORM 456 -> 2205 (2205 has no OJFF), the CLONE of 444 is placed at OTHER. The translator writes `CreateCreatureObjectOffset("D1C00444","DS2205",[96.0])` (DS444.baf:101, D2RG3615.baf, S237E3B3.d, S23802E2.d, S238DA87.d), but DSUN does not update OTHER when a create fails, so it places the copy at the previous OTHER. When the TRANSFORM target has no OJFF, keep the previous OTHER register (`C.set_register` in the REQUEST 9 arm of `tools/translate/actions.py`). Check what GemRB does with a reference object that doesn't exist.

**Justification:** this is the only place the missing-OJFF TRANSFORM changes what the player sees: a hostile 51 should appear when 560 is attacked, and in the port none does.

## Result (2026-12-11)
**Result:** done. GETXY of an object with no OJFF leaves gname[1]/[2] as they were, and a TRANSFORM into one keeps the OTHER register (`Ctx.no_ojff`, `tools/translate/actions.py`). `lnum[n] = gname[1|2] +- k` is now recorded as a cell, and `+=` / `-=` / ADD move it (`_cell_shift`). So DS560's CLONE of 51 becomes `CreateCreatureObjectOffset("D1C00051",Player1,[0.96])`, and the 444 copies go to DS456 instead of DS2205.
- Checked against a Stage A baseline: DS2208.baf is now `CreateCreatureObjectOffset("D1C00043",Player1,[288.-288])` (+6/-6 cells, scale 3). D2RG39's 526 clone at `"DS264",[0.0]` is correct: GPL 272 has no ADD between `lnum = gname[1|2]` at 0x0035/0x003a and the CLONE at 0x00a2.
- `tests/scenarios/ds2_clone_after_missing_getxy.json`: `harness.py --ds2 --prove` gives main FAIL (4/6) and this build PASS (6/6).
