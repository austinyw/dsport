---
type: task
title: 'DS1 translation gap: conditions on engine-computed gnum and arithmetic between globals (72 sites)'
description: 'gnum[95]/[85]/[52] hold values the engine computed (44 condition sites, 138 lines assumed true) and WORD+=/-= between globals is not expressible (28).'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/translate/core.py, tests/scenarios]
tags: [translation, ds1, todo-gap]
verify: [count_creatures_cap, rand_arithmetic, init_arm_sets]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: engine-computed gnum and global arithmetic

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- `condition: gnum[N] holds a value the engine computed` 44 sites: gnum[95] 92 lines, gnum[85] 29, gnum[52] 17, gnum[62] 6 (G0690001 `72@0x1dc0 IF(7683)`).
- `arithmetic assignment not expressible` 28: `WORD-=(gnum[95], gnum[62])` 18 (G20304C7 `200@0x0ae4`), `WORD+=(lnum, gnum)` 4, `WORD+=(gnum, gnum)` 3. The same gnum[95] as above: one mechanism.
- The local twin is [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md) (lnum filled by GET_/REQUEST).

## Approach
1. Find what sets gnum[95]/[85]/[52] (REQUEST return, GET_ command, arithmetic).
2. Global-to-global arithmetic: look for a variable-operand action in GemRB (`tools/kb.py IncrementGlobal`, the GemRB actions page); else constant branches.
3. Then the conditions on them translate as plain Global tests.

## Done when
The group shrinks (before/after count from `tools/todo_summary.py ds1` in the result line), a scenario for the most common form passes, and `harness.py --all` passes.

## Result
**Result (agent, 2026-12-10):** `todo_summary.py ds1`, main's build -> this branch: `condition: gnum[N] holds a value the engine computed` 40 -> 14, `arithmetic assignment not expressible` 31 -> 1, all sites 1543 -> 1430, conditions assumed true 548 -> 497. (main's `work/` may be from an older commit; the other groups barely moved: lnum 142 -> 143.)
- gnum[95]/[85] are DS1's COUNT_CREATURES (REQUEST 20) and are used only for the creature cap: every test compares with 23..36, `> 32` culls a group (GPL 74@0x016a teleports every copy off the map, counting them in gnum[62]), `< 30` allows a spawn. GemRB has no cap, so `actions.set_call` takes the count as 0 (DS1, `REQUEST(20, gname[8], ..)` only). Dialogs used to assume `> 32` true (G20304C7 always culled 54/52/55/150); scripts skipped the spawn bodies (D1RG1E init: 6 gladiators).
- `v += w` / `v -= w` with both variables -> `AddGlobals` / `GlobalSubGlobal` (in 0.9.5's action table; added to `gemrb/override/action.ids` as 412 with four S params, merged by `baf.py` to `"GLOBALname"`). Added to the ONE_TICK sets in bafbuild/instances.
- gnum[52] (`gnum[51] | 256`) and the other 14 sites are a separate mechanism: [gap-cond-gnum-leftovers](/tasks/gap-cond-gnum-leftovers.md).
- Scenario `count_creatures_cap` (`--prove` OK: main FAIL, this build PASS). It reruns the init in the settled area, because on arrival the init's queued actions were lost: [init-queue-lost-on-arrival](/tasks/init-queue-lost-on-arrival.md), pitfall added.

**Result (agent, 2026-12-10, after verifier fail 1):** main merged in (5f6b693a); `harness.py --all` then failed only `dialog_self_move` (182/183, also on the pre-merge branch): `AddGlobals("L157N00","GN060")` summed globals the translation never wrote (GPL 157@0x0be3 `gnum[60..62], gnum[4] = SEARCH(..)` count the party's spell components, OPAQUE), and the dropped `SetGlobal("L157N00",0)` left the target unstored, so Notaku's "sell spell components" reply showed with no components. Fix (8a425569, `actions._addsub`): var-var arithmetic only when neither global is OPAQUE/STALE/bits, a known target value is stored first, and the sum stays a runtime value (later tests read the global, not "assumed true"); otherwise "not expressible" as before. `todo_summary.py ds1` main -> branch: engine-computed gnum 40 -> 6, arithmetic not expressible 31 -> 12, all sites 1505 -> 1432. `dialog_self_move` and `count_creatures_cap` pass; `harness.py --all` 185/185 passed (893s) on 8a425569.

**Result (agent, 2026-12-10, after finish refusal 1):** main merged again (d71a64a2); action.ids conflict: main's GiveObjectGoldGlobal keeps 411, GlobalSubGlobal moves to 412 (also in 	ools/gen_ids.py EXTRA_ACTIONS, and the docs/scenario text). Suite gate: see the gate receipt for 7c7e73a6+.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: Not a code defect: the `harness.py --all` part of "Done when" could not be checked, because the user's work/workers.stop killed my full DS1 run after 48 scenarios (dialog_self_move, door_stuck and door_blocks were cut off mid-run) and the guard refused a rerun. Once the stop is lifted, run `harness.py --all` (and `--prove count_creatures_cap`) again; if they pass, nothing in the branch needs changing. The author could also make the GlobalSubGlobal check run through a translated script (e.g. the G20304C7 dialog path) instead of a raw `do`.

- check-done-when: fail - `todo_summary.py ds1` vs `--main` shows the engine-computed gnum group at 40 -> 14 and "arithmetic assignment not expressible" at 31 -> 1, and `count_creatures_cap` passed in my run, but `harness.py --all` was killed by the user's workers.stop after 48 scenarios (the 3 running at that moment, dialog_self_move/door_stuck/door_blocks, show FAIL, door_stuck with "no done event") and the rerun was refused, so "--all passes" is unverified.
- check-scenarios: pass - `count_creatures_cap` checks GN095 == 6 and the DS150 gladiators after D1RG1E's translated init fires (it reruns the init by resetting DS_AREA), which tests the COUNT_CREATURES = 0 path, though its GlobalSubGlobal check is only a raw `do` of the action, not a translated script.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/count_creatures_cap.json`; no existing expect, wait or timeout was changed.
- check-todo-delta: pass - the Result line records all sites 1543 -> 1430, and my own `todo_summary.py ds1` run shows 1505 (main's work/) -> 1430 on this branch, a positive burndown.
- check-followups: pass - gap-cond-gnum-leftovers covers the 14 remaining sites with a different mechanism and init-queue-lost-on-arrival is a separate harness/init bug, neither is part of this task's "Done when".

## Finish

### Finish refusal 1 (2026-12-10)

Reason: gap-cond-engine-gnum: ds1: flaky (passed only on rerun): record_dialog_starts REFUSED conflict gemrb/override/action.ids gap-cond-engine-gnum: merge conflict in gemrb/override/action.ids: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/translation/translator-internals.md Auto-merging gemrb/override/action.ids CONFLICT (content): Merge conflict in gemrb/override/action.ids Auto-merging tools/translate/actions.py Automatic merge failed; fix conflicts and then commit the result.
