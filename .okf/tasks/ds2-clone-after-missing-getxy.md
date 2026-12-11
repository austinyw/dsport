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
- TODO sites (`tools/todo_summary.py`, Stage A, merge base a8383b80 → HEAD), targeting the "CLONE ... creature placed at a computed cell" group: DS2 4209 → 4183 (-26), DS1 1417 → 1403 (-14).
- `tests/scenarios/ds2_clone_after_missing_getxy.json`: `harness.py --ds2 --prove` gives main FAIL (4/6) and this build PASS (6/6).

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: The task touches `tools/translate/` but its Result line does not give the before/after `tools/todo_summary.py` site totals or the group it targeted, as AGENTS.md:13 requires. Add them to the Result: DS2 4209 → 4183 sites (-26) and DS1 1417 → 1403 (-14), measured from merge base a8383b80 to HEAD, targeting the "CLONE ... creature placed at a computed cell" group. Nothing else needs changing: the prove run, both gates and the translated output all check out.

- check-done-when: pass - I rebuilt DS2 at HEAD: `DS560.baf:11` is now `CreateCreatureObjectOffset("D1C00051",Player1,[0.96])` where main still has the CLONE TODO, `DS444.baf:101` uses `"DS456"` in place of `"DS2205"`, and `harness.py --ds2 --prove ds2_clone_after_missing_getxy` gave "main's game FAIL 4/6, this build PASS 6/6"; the DS2 gate passed 13/13 and the DS1 gate 15/15.
- check-scenarios: pass - The new `ds2_clone_after_missing_getxy` only uses `do`/`py` to position the party; Player1's own `Attack("DS560")` fires the translated attack handler, and the expects check things the scenario never sets (`Exists("DS51")`, `Allegiance("DS51",ENEMY)`, `!Exists("DS560")`).
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the new scenario file and changes no existing expect, wait or timeout.
- check-todo-delta: fail - The task's Result has no before/after `todo_summary.py` totals, which AGENTS.md:13 requires; my own Stage A runs give DS2 4209 → 4183 and DS1 1417 → 1403 (merge base a8383b80 vs HEAD), so the delta itself is a reduction, not a loss.
- check-followups: pass - `git diff main...HEAD --name-status -- .okf/tasks` shows only the task's own file changed and no new tasks filed.

## Finish

### Finish refusal 1 (2026-12-11)

Reason: REFUSED conflict tools/translate/actions.py ds2-clone-after-missing-getxy: merge conflict in tools/translate/actions.py: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/translation/translator-internals.md Auto-merging tools/translate/actions.py CONFLICT (content): Merge conflict in tools/translate/actions.py Auto-merging tools/translate/bafbuild.py Automatic merge failed; fix conflicts and then commit the result.

Resolved (2026-12-11): `git merge main`; the TRANSFORM arm keeps main's `_gone` handling and only drops the new object from `_gone` / sets OTHER when it has an OJFF.
After that merge the DS2 build ran out of memory three times (MemoryError in `dlgbuild` merge/run): main now seeds `getxy` = Player1 at a talk handler's start, so `_cell_shift` reached dialogs and a loop stepping `lnum` made a new env state each pass. A cell variable now moves once; a second shift forgets it. Standalone DS2 build after the fix: exit 0, peak 8.5 GB (sampled); DS560 and DS444 output unchanged (`D1C00051` at `Player1,[0.96]`, `D1C00444` at `DS456`).
