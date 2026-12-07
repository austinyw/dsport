---
type: task
title: 'DS2 baseline regression: ds2_allegiance, ds2_death_give, ds2_journal_end now fail on main'
description: 'main''s DS2 baseline lost 3 scenario(s) that passed before; merged since: screenshot-crop-helper, ds2-area-transition-cinematics, tavern-rooms, pc-voice-choice-ui, upstream-gear-palette-shift, kb-section-reader, upstream-mrs-checklist, xp-share-dead-members, buildstamp-not-build-lib-ticks, gemrb-library-logic-runner-build, receipt-key-tree-not-build, ds1-scroll-spells-spl, ds2-default-party-start-state.'
status: draft
task_state: done
priority: 1
size: S
depends_on: [/tasks/ds2-temple-creature-script-size.md, /tasks/ds2-d2rg44-load-hang.md]
touches: []
tags: [testing, regression, baseline, needs-quiet]
verify: [ds2_allegiance, ds2_death_give, ds2_journal_end]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-06T14:06:20Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

**Result (2026-12-07):** closed, same cause as [-1](/tasks/baseline-regression-2026-12-06-1.md): D2RG44/start-area script loading under load, fixed by [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and ship's buffered BCS read (#2588), measured in [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md). Main's post-merge DS2 baseline (2026-12-07 13:56, main c208bcee): 28/28 in 177 s at -j4, no reruns; `ds2_allegiance` 20 s, `ds2_death_give` 19 s, `ds2_journal_end` 79 s. At the 16-slot cap (3 runs at -j16, `--retry 0`) all three passed every run.

## Context
- Lost scenarios: `ds2_allegiance`, `ds2_death_give`, `ds2_journal_end`
- Merged since the previous baseline: screenshot-crop-helper, ds2-area-transition-cinematics, tavern-rooms, pc-voice-choice-ui, upstream-gear-palette-shift, kb-section-reader, upstream-mrs-checklist, xp-share-dead-members, buildstamp-not-build-lib-ticks, gemrb-library-logic-runner-build, receipt-key-tree-not-build, ds1-scroll-spells-spl, ds2-default-party-start-state
- Previous baseline: 2026-12-06 06:24:56 at main 7e84301ee2d84b041b25de8c475b2377fe15c68e (21/21 passed in 369s (-j4), reruns 123s)
- This baseline: 2026-12-06 09:06:20 at main 66db7f3cf7b6c3893da04401abfbe0aa6264c5a4 (18/21 passed in 925s (-j4), reruns 994s)
- Full output: `build/baseline-ds2.txt`; result `build/baseline-ds2.json` (both overwritten by the next
  baseline: copy what you need first).

## Approach
1. Rerun each lost scenario alone in a worktree (`tools/harness.py --ds2 <name>`) to rule out a flake.
2. Find which merge broke it (revert one merged slug at a time in the worktree, or `git bisect` over the merges).
3. Fix it, or file a task for the merged slug's owner area and revert there.

## Done when
- `tools/harness.py --ds2 --all` on main passes every scenario listed above.

## Findings (2026-12-06, worker): not a code regression, machine load (same as -1)
Same three scenarios and same signature as [baseline-regression-2026-12-06-1](/tasks/baseline-regression-2026-12-06-1.md):
every failure is a timeout. Baseline: `ds2_allegiance` `end: timeout` at 97 s / 69 s (rerun); `ds2_death_give` and
`ds2_journal_end` stop while entering D2RG44 (last log line `Found 'DS429.bcs'`) and end at 282 s / 402 s with
`no done event (crash? exit code 1)`. The baseline took 925 s + 994 s reruns, against 369 s + 123 s before.
- Alone, worktree built at main 2286109d, 5 GemRB instances at start, 15 at the end: all pass.
  `ds2_allegiance` PASS 10/10 32 s, `ds2_death_give` PASS 6/6 210 s, `ds2_journal_end` PASS 28/28 292 s.
- `harness.py --all --ds2` (-j4) in the same worktree straight after: 19/21. `ds2_allegiance` timeout 62 s, rerun 63 s
  (`ready` and 5/5 expects, then timeout); `ds2_journal_end` 402 s, rerun 363 s; `ds2_death_give` 282 s, rerun PASS 240 s;
  `ds2_ward_door` flaky (rerun PASS 51 s).
- No merge was bisected: the scenarios pass alone on current main, so no merged slug broke them.

The cause (load time counted against the scenario timeout, D2RG44's huge BCS loads, a DS1-only slot cap) is already
the open task [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md); these numbers are added to it. No new task.

## Answer (user, 2026-12-07)
Leave it open until the cause is known; see [baseline-regression-2026-12-06-1](/tasks/baseline-regression-2026-12-06-1.md). Waits on [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md) and [ds2-d2rg44-load-hang](/tasks/ds2-d2rg44-load-hang.md), then a suite run on main decides.

## Open question for the user (answered above)
"Done when" needs `--all --ds2` on main to pass these three, which this machine under worker load cannot show until
ds2-d2rg44-load-hang lands. Close this (and -1) as load, or keep them open until that task lands? A quiet-machine run
from main (`.venv/Scripts/python.exe tools/harness.py --all --ds2`) would confirm it.
