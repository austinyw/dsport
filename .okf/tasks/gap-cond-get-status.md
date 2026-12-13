---
type: task
title: 'DS1 translation gap: GET_STATUS and RAND conditions (68 sites, including locals set from RAND)'
description: 'Comparisons on GET_STATUS(obj) 22 and RAND (15 in comparisons, 7 as a command), plus 24 sites where lnum[n] = RAND(k) is tested later (GPL 137@0x0aaf lnum[1] = RAND(30)); was gap-cond-lnum-rand.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/translate/core.py, tools/translate/bafbuild.py, tools/translate/dlgbuild.py, tools/translate/actions.py, tools/plain/dsrc.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios]
verify: [rand_compare_lt, rand_local_set, get_status_dead, click_jasmine, reply_random_outcome, rand_arithmetic, ability_roll_chains, give_items, healer_party_hurt]
tags: [translation, ds1, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# DS1 gap: GET_STATUS and RAND conditions

**Opened (agent, 2026-12-04):** from [ds1-translator-gaps](/tasks/ds1-translator-gaps.md). Site counts from `tools/todo_summary.py ds1` (region and script-dialog reports, unique GPL sites) at main 4e6ae3d.

## Context
- In `condition: comparison`: `GET_STATUS(name(-20)) > 2` 22 (G0760063 `76@0x010b`), `RAND(99) < gnum[77]` 15 (D1RG03.baf `GPL98@0x000b`); `condition on command RAND` 7.
- GemRB: `RandomNum(range, n)` / `RandomNumGT/LT`; status: find what GET_STATUS returns (dead/held/...?).

## Approach
1. RAND against a constant -> `RandomNumLT`; against a global -> a few constant branches if the global is constant-set.
2. GET_STATUS: find the values and map to `Dead`/`StateCheck`.
3. Locals set from RAND (below): see why the existing RAND paths (`rand_range` -> `SetGlobalRandom`, `rand_alternatives` forks) leave them OPAQUE (too wide to fork, or set in a script where the value is never written); where `SetGlobalRandom` already writes the global, translate the later test on the global (it is OPAQUE only to the static walk); otherwise split the RAND into exclusive `RandomNum` cases.

## Locals set from RAND (merged from gap-cond-lnum-rand, user, 2026-12-12)
From [gap-cond-engine-lnum](/tasks/gap-cond-engine-lnum.md), whose tally (`lnum[N] holds a value the engine computed`, 125 unique sites after it) has RAND as the largest feeder left: 24 sites, e.g. GPL 137@0x0aaf `lnum[1] = RAND(30)` followed by several tests on `lnum[1]`. Each site skips its body or assumes it true, so random events (encounters, loot, lines) always or never happen. Same fix family as the direct RAND comparisons above, so one task covers both.

## Done when
Both groups shrink (before/after counts from `tools/todo_summary.py ds1` in the result line: the GET_STATUS/RAND comparisons and the `lnum` set from RAND), a scenario for the most common form of each passes (a RAND comparison and a local set from RAND), and `harness.py --all` passes.

## Result
**Result (agent, 2026-12-12):** done. `tools/todo_summary.py ds1`: 1,299 -> 1,218 sites (lnum group 125 -> 99). RAND/GET_STATUS comparisons 41 -> 5 sites (after verifier fail 1: `RAND(m) + k == c` is translated too, so GPL 20@0x0182 `(RAND(18) + 1) == 1` is gone) and locals tested after `lnum = RAND` 24 -> 0 (`build/rand_lnum_count.py`-style tally: last `lnum[N] =` before the site is a RAND; main's todo vs the branch's). Left: 5 `RAND(a op b)` argument sites -> [rand-comparison-argument](/tasks/rand-comparison-argument.md). `RAND(m)[+k] op c` -> RandomNumLT/GT, `RAND(99) < gnum[77]` over the global's values, bare `RAND(m)`; `v = RAND(m)+c` -> SetGlobalRandom(v,c,c+m) and later tests on v test the roll (not the global, which a same-block trigger reads before the action runs: S0564604); GET_STATUS > 2 -> Dead (alive 0, dead 3), also through a local (CALL_VARS). Dialog RandomNumLT/GT are pinned by `"random"` like RandomNum (dsrc.pin_random, DSHarness.Eval). Side effects: GPL 98 (region-entry random encounter, `RAND(99) < gnum[77]`) is now translated instead of skipped (DS1 BAF 6.7 -> 10.2 MB; the encounter rolls now run); G0760063 gained s5/s6 (click_jasmine now expects s30, ability_roll_chains s24/s25); give_items starts with `SPRITE_IS_DEADDS14` = 1 (Tanelyv's reward root now tests GET_STATUS of DS14 -> Dead); healer_party_hurt sets GF083 in `pre_globals` (DS6.baf's hurt-party greeting could fire before `globals` landed and cut into the talk). Scenarios: rand_compare_lt, rand_local_set, get_status_dead (all pass). Docs: gpl-script-translation.md, Mechanics. After verifier fail 1: `harness.py --all -j4` 250/250 passed (DS1, 1316 s).

## Verifier

### Verifier fail 1 (2026-12-12)

Reasons: `harness.py --all` does not pass. ability_roll_chains still expects DTG0760063 23001 and 24001. On this branch G0760063's chain states moved to s24 ("yanks at the chains, but is unable…") and s25 ("…snapping them"), because of the same s5/s6 insertion that made click_jasmine move to s30. Update its two expects to 24001 and 25001 and fix the labels to match. give_items (Tanelyv, "no continue/end on this page", rewards not created) and healer_party_hurt (reply L012S00 not offered) also failed after their reruns. I did not check whether those two also fail on main: the author should find whether the new RAND, lnum or GET_STATUS translation changed those dialogs and fix them or their scenarios, then rerun the full `--all`, not only the gate set. The Result line should also say 6 sites are left, not 5: GPL 20@0x0182 `(RAND(18) + 1) == 1` is a new untranslated site, and no follow-up task covers it.

- check-done-when: fail - Both groups shrank (`build/rand_lnum_count.py` on main's todo gives 24 lnum sites and 41 comparison sites, on the branch 0 and 6), and the new scenarios pass, but my `tools/harness.py --all -j4` ended "247/250 passed … EXIT 1": ability_roll_chains, give_items and healer_party_hurt still failed after their reruns.
- check-scenarios: pass - rand_compare_lt starts through `talk` and get_status_dead through `click`, and both play the dialog. rand_local_set opens S0564604 with the same `StartDialogOverride` call the translated D1RG2711.baf uses, then plays the RandomNumGT reply. Every expect reads a DT* variable the dialog sets on exit, and build/prove.json shows base FAIL / head PASS for all three.
- check-loosened: pass - The only change to an existing scenario is the expect in click_jasmine moving from 29001 to 30001. The task says why (G0760063 gained s5/s6), and the branch's G0760063.d shows the 'No' reply now does `GOTO s30` where main's did `GOTO s29`.
- check-todo-delta: pass - The task records the change in its Result line (`todo_summary.py ds1` 1,299 -> 1,219 sites, lnum group 125 -> 99), and my `todo_summary.py ds1` run shows the branch at 1219 sites with the lnum group at 99, compared with 126 in the main checkout's work/; the delta is a reduction, not negative.
- check-followups: pass - rand-comparison-argument (5 `RAND(a op b)` sites) and ds1-region-random-encounters (checking the GPL 98 encounters that now run) are both outside this task's "Done when".
