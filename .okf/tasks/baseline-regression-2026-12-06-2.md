---
type: task
title: 'DS2 baseline regression: ds2_allegiance, ds2_death_give, ds2_journal_end now fail on main'
description: 'main''s DS2 baseline lost 3 scenario(s) that passed before; merged since: screenshot-crop-helper, ds2-area-transition-cinematics, tavern-rooms, pc-voice-choice-ui, upstream-gear-palette-shift, kb-section-reader, upstream-mrs-checklist, xp-share-dead-members, buildstamp-not-build-lib-ticks, gemrb-library-logic-runner-build, receipt-key-tree-not-build, ds1-scroll-spells-spl, ds2-default-party-start-state.'
status: draft
task_state: open
priority: 1
size: S
depends_on: []
touches: []
tags: [testing, regression, baseline]
verify: [ds2_allegiance, ds2_death_give, ds2_journal_end]
generated:
  by: tools/mainbuild.py (baseline-regression-task)
  at: 2026-12-06T14:06:20Z
---

# DS2 baseline regression on main (2026-12-06)

**Opened (mainbuild, 2026-12-06):** the baseline `harness.py --all --ds2` run on main
found scenarios failing that passed in the previous baseline. Each merge passed its own suite gate against main as
it was at its `start`; together they broke main.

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
