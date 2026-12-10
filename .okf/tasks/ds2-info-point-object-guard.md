---
type: task
title: 'DS2 handlers guarded by InMyArea of an info-point object never run'
description: 'Translated handlers that act on a non-actor object (an info point, e.g. object 1014 in D2RG32) get InMyArea("DS1014") / !StateCheck guards, which are always false since no actor has that name; D2RG3202 (GPL 301) never fires. Drop or replace the guard for objects placed as info points.'
status: draft
task_state: done
parent: ds2-request-codes-rest
priority: 4
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [ds2, translator]
verify: [ds2_info_point_guard, ds2_request_codes]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 handlers guarded by InMyArea of an info-point object

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md). D2RG32's move trigger Move2 (D2RG3202, GPL 301@0x0078) has `InMyArea("DS1014")` and `!StateCheck("DS1014",2048)` in its condition. Object 1014 is placed only as info points `Obj1014_0` / `Obj1014_1` (its USE handler D2RG320B), with no actor or sensor host, so the guard is always false. In a harness run (start D2RG32 at [5700, 456], walk to [5880.456]), `InMyArea("DS1014")` was false and `F7_1014` stayed 0, while GF665 was set by another block. DS202's block has the same guard.

## Leads
- Find where bafbuild adds the per-object presence guard and skip it when the object id is a placed info point or door (no actor), or test the info point's presence differently.
- Once fixed, the scenario dropped from the parent fits here: walk into Move2 and expect `Global("F7_1014","GLOBAL",1)` (REQUEST 49 SET_FIELD 7 -> `F7_<oid>`).

## Done when
D2RG3202 fires in a scenario and sets `F7_1014`; the other guarded info-point handlers are checked.

**Result (2026-12-10):** done. `RANGE(x, name(-N)) != 999` in a script is now `const True` when N is fixed scenery of the script's region (`bafbuild.scenery_ids`: in the region's ETAB, no ARE actor anywhere, not a creature/template/returning object, not a literal TRANSFORM subject (`core.scan_transforms`, `ctx.transformed`), no sight/attack trigger (`core.scan_sensed`, `ctx.sensed`: those get a sensor actor DS<N>), not a transformed info point; `core.scenery_of`, used by `presence_formula` and `range_formula`). D2RG3202 now has one block for GF665 = 0 that sets `F7_1014` (was: InMyArea("DS1014") + !StateCheck, always false). Other guarded handlers checked: D2RG320B (1014's USE handler) and DS202 (NOORDERS handler 2) take the "1014 here" path too; the other DS2 folds are 1002 (D2RG33), 5803 (D2RG39 init), 5815-5826 (D2RG3918-3923, DS277), 6095/6097/6098 (D2RG36): 23 DS2 BAF files change, all only by dropping that guard's split. A first version also folded 2202 (TRANSFORMed into 2201) and 445 (sensor host, TRANSFORMed into 139); the TRANSFORM and sensor exclusions keep them on InMyArea. DS1 BAF byte-identical to main's. Scenario `ds2_info_point_guard` (walk into Move2, expect GF665 = 1 and F7_1014 = 1): `--prove` main FAIL (1/2), this build PASS. `tools/todo_summary.py` (group targeted: InMyArea/presence guards of fixed scenery objects): ds2 4271 -> 4270 sites (bodies skipped 800 -> 799, lines 11891 -> 11887; `--main` vs this worktree's work/), ds1 1543 -> 1543. Follow-up: [ds2-scenery-exists-rect](/tasks/ds2-scenery-exists-rect.md) (`Exists("DS1002"[rect])`, 83 lines in D2RG33, always false the same way).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The task touches tools/translate/ (bafbuild.py, core.py, driver.py) but its Result line leaves out the before/after `tools/todo_summary.py` site totals that AGENTS.md requires of translator tasks; add them (my run: ds2 4271 → 4270 sites, bodies skipped 800 → 799; ds1 1543 → 1543) along with the group the change targeted (InMyArea/presence guards of fixed scenery objects); everything else checks out.

- check-done-when: pass - My rebuilt DS2 game passes `harness.py --prove ds2_info_point_guard --ds2` (main's game FAIL 1/2, this build PASS 2/2, F7_1014 = 1 after walking into Move2), `ds2_request_codes` passes 15/15, and the generated D2RG3202.baf has lost its InMyArea("DS1014")/!StateCheck guard while the DS1 BAF matches main's.
- check-scenarios: pass - The new `ds2_info_point_guard` scenario walks the party into Move2 (`move` to [5880,456]) and expects GF665 and F7_1014, which only the translated D2RG3202 script sets, never the scenario.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/ds2_info_point_guard.json`, and no existing scenario is changed.
- check-todo-delta: fail - The task touches tools/translate/ but its result line has no before/after `todo_summary.py` totals, which AGENTS.md requires; my run shows DS2 at 4271 on main and 4270 on this branch (bodies skipped 800 to 799) and DS1 unchanged at 1543.
- check-followups: pass - The filed `ds2-scenery-exists-rect` covers `Exists("DS1002"[rect])` box tests in D2RG33, which are a different trigger form from this task's InMyArea presence guard and are not part of its "Done when".
