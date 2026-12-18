---
type: task
title: 'DS2 partial Stage A: the scripts phase takes minutes for one region'
description: 'A one-region DS2 Stage A spends most of its time in the scripts phase (bafbuild.translate_inits, no pool): 284 of 347 s for region 32, and over 10 min for region 3E, whose first run ended with exit -1 and no traceback after the dialogs phase. Find what it does for regions that are not built and cut it.'
status: draft
task_state: proposed
parent: worktree-partial-stage-a
priority: 3
size: M
depends_on: []
touches: [tools/bafbuild.py, tools/build_ds2.py]
tags: [build, ds2]
---

# DS2 partial Stage A: the scripts phase takes minutes for one region

**Found by** [worktree-partial-stage-a](/tasks/worktree-partial-stage-a.md) (2026-12-18), which made worktree builds partial by default.

## Evidence (worktree runs, `DS_JOBS=1`, 2026-12-18)
- `build_ds2.py a 32`: `timing: ds2 Stage A-partial 346.9 s (1 workers): scripts 283.9, ui-art 27.6, dialogs 22.9, ...`.
- `build_ds2.py ab` picking region 3E (`ds2_allegiance`): printed `dialogs: {'dialogs': 16, 'states': 3583, 'todo': 56}`, then nothing; the process ended with exit -1 and no traceback. A rerun with `-X faulthandler` was still in the scripts phase after 10 min (stopped by the session's time limit).
- The dialog pool is not involved: `driver._drain` is the only pool user, and the scripts phase (`bafbuild.translate_inits`) runs in the main process either way. DS1's scripts phase for region 27 took 1.4 s.

## Do
Profile `translate_inits` on a DS2 partial (region 3E and 32): find whether it walks every region's handlers or loops on references into unbuilt regions, and why 3E ended with exit -1 (memory? stack?). Done when a DS2 one-region partial finishes in about the ui-art + dialogs time (~1-2 min).
