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
verify: [rand_compare_lt, rand_local_set, get_status_dead, click_jasmine, reply_random_outcome, rand_arithmetic]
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
**Result (agent, 2026-12-12):** done. `tools/todo_summary.py ds1`: 1,299 -> 1,219 sites (lnum group 125 -> 99). RAND/GET_STATUS comparisons 41 -> 5 sites and locals tested after `lnum = RAND` 24 -> 0 (`build/rand_lnum_count.py`-style tally: last `lnum[N] =` before the site is a RAND; main's todo vs the branch's). Left: 5 `RAND(a op b)` argument sites -> [rand-comparison-argument](/tasks/rand-comparison-argument.md). `RAND(m)[+k] op c` -> RandomNumLT/GT, `RAND(99) < gnum[77]` over the global's values, bare `RAND(m)`; `v = RAND(m)+c` -> SetGlobalRandom(v,c,c+m) and later tests on v test the roll (not the global, which a same-block trigger reads before the action runs: S0564604); GET_STATUS > 2 -> Dead (alive 0, dead 3), also through a local (CALL_VARS). Dialog RandomNumLT/GT are pinned by `"random"` like RandomNum (dsrc.pin_random, DSHarness.Eval). Side effects: GPL 98 (region-entry random encounter, `RAND(99) < gnum[77]`) is now translated instead of skipped (DS1 BAF 6.7 -> 10.2 MB; the encounter rolls now run); G0760063 gained s5/s6 (click_jasmine now expects s30). Scenarios: rand_compare_lt, rand_local_set, get_status_dead (all pass). Docs: gpl-script-translation.md, Mechanics.
