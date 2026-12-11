---
type: task
title: 'DS1 translation gap: which object a register holds (field of special N, 39 sites)'
description: '`(special N).72 == name(-M)` switches: GPL124 sets SET_OTHER(gname[8]) and switches on gname[12] (20 sites); gname[8] 9, gname[7] 7.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
verify: [use_register_other]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: register-identity switches

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- Group `condition: field of (...)` 39 sites: special 44 (gname[12], the SET_OTHER register) 20, all in GPL124 (rgn28 info point 1311, `GPL124@0x0e47 IFCOMPARE(name(-1311), 3716)`, after `SET_OTHER((special 40).72)` at 0x0e35); special 40 (gname[8]) 9 (`!=` assumed true, S002DEFB `2@0x24bb`); special 39 (gname[7]) 7; special 38 3.
- gname[7] in USEWITH handlers is already resolved (object-triggers.md, "USEWITH"); SET_OTHER of a constant sets `env["_reg12"]` (translator-internals.md).

## Approach
1. SET_OTHER(gname[8]) followed by a switch on gname[12]: treat gname[12] as an alias of gname[8].
2. gname[8] == object in a handler registered on several objects: split per registration (the object is known per handler copy).
3. Record leftovers.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result (agent, 2026-12-11)
Result: DS1 `condition: field of (...)` 32 → 17 sites (`tools/todo_summary.py ds1` numbers via `summarize()`, pre-change build vs this branch; all untranslated sites 1,374 → 1,348, bodies skipped 340 → 325, `SET_OTHER of a computed object` 1 → 0, no new todo line).
- Approach 1 and 2 turned out to be one fact: DSUN.EXE puts an object trigger's target in gname[8] before the handler runs (yuan-ti dsun-exe-reference "Trigger lists": "the checks set ... `37B7:0003` the target"; `37B7:0003` = gname[8], same doc). `bafbuild.OBJECT_TRIGGERS = 'UKAP'` (USE, LOOK, ATTACK, PICKUP): each handler copy starts with `_reg8` = its object (USEWITH already did). In a LOOK/USE click handler gname[7] is the clicked object for `core.obj_id` / `core.field_obj` too, so `RANGE(gname[5], gname[7])` (GPL 124@0x0e1f) now leaves gname[8] known instead of clearing it.
- GPL 124 (15 D1RG28 wheels, one USE handler): `SET_OTHER(gname[8])` resolves and the `gname[12].72 == name(-N)` switch folds per copy. Wheel 1311 now prints "The wheel is broken." (S1248710); the other wheels set their door (lnum[6]) and reach the still-open `RANGE(..., NUMTONAME(lnum[6]))` gap.
- Scenario `use_register_other` (click wheel 1311 → S1248710) passes.
- Suite rerun after verifier fail 1 (agent, 2026-12-11, no stop file): DS1 `harness.py --all` 214/214 passed in 1123s (skill_dialog_trap PASS 25s, skill_dialog_pickpocket PASS 25s; dialog_event_cell_row, failing on main, failed once and passed on rerun), DS2 `--all --ds2` 59/59 passed in 414s; `session.py gate --build` passed for ds1 and ds2.
- Leftovers (17 sites), filed as [gap-cond-register-leftovers](/tasks/gap-cond-register-leftovers.md): GPL 137@0x11c6/0x1170/0x119e (gname[12] vs name(-29), 9), GPL 137@0x10bc (gname[8] == name(-37), 4 copies), GPL 114 script dialog (gname[6]/[7], 4 sites x 3 dialogs), GPL 122@0x0260, 46@0x0903, 57, 47, 26, 86, 164, 141 (one each).

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: The DS1 suite did not finish and the DS2 suite did not run, because a user stop (`work/workers.stop`) blocked all builds and test runs partway through. My DS1 `harness.py --all` logged FAIL for skill_dialog_trap and skill_dialog_pickpocket with no summary line, and I could not rerun them to tell whether the stop or the change caused it. Once the stop file is gone, rerun those two scenarios and the full `harness.py --all` (DS1 and `--ds2`); the branch passes if they all pass, since every other check passed.

- check-done-when: fail - Stage A and `todo_summary.py ds1` show the group going from 32 (main) to 17 (branch) and `use_register_other` passes, but my `harness.py --all` showed FAIL for skill_dialog_trap and skill_dialog_pickpocket with no summary, and reruns were blocked by `work/workers.stop`, so the "all pass" line is not shown.
- check-scenarios: pass - `use_register_other` clicks wheel 1311 at (2272,2888) and waits for dialog S1248710; its only expect reads TU1311, which the translated D1RG28 init sets, and `--prove` gave main FAIL / branch PASS.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/use_register_other.json`; no existing scenario changed.
- check-todo-delta: pass - the task records 1,374 → 1,348 untranslated sites and 32 → 17 field-of sites, and my rebuild gives the same: 1348 sites, 325 bodies skipped, 17 field-of, against main's 1374 / 340 / 32.
- check-followups: pass - `gap-cond-register-leftovers.md` is the 17 leftover sites that this task's approach step 3 says to record, not part of its "Done when" (shrink the group, one scenario, suite passes).
