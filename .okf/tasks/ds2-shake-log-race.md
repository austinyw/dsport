---
type: task
title: 'ds2_shake: ScreenShake log check races the scenario end'
description: 'The suite gate failed ds2_shake once: its log step looks for "Action: 254 screenshake(" but the runner can end the scenario before D2RG3801 runs its second action. Make the scenario wait for the ScreenShake action.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
parent: psionics-effects-telepathy
touches: [tests/scenarios/ds2_shake.json, .okf/project/pitfalls.md]
tags: [suite-fix, ds2, harness]
verify: [ds2_shake]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T04:00:00Z
---

# ds2_shake: ScreenShake log check races the scenario end

## Goal
`session.py gate psionics-effects-telepathy --build` (2026-12-10) failed `ds2_shake` on the lib runner with `expect FAIL SHAKE: D2RG3801 ran ScreenShake`. In `build/lib_ticks/runner-ds2.log`, `RUN end ds2_shake` came at line 1589 and `[GameScript/WARN]: Action: 254 screenshake(...)` came after it, at line 1647. The `until Global("GF213")` step is satisfied by `SetGlobal`, the first action, and the `log` step runs before ScreenShake, the next action, executes. Run on its own, the scenario passed 3 out of 3 times, so it is timing-dependent.

Result: added a 1500 ms `wait` after the `until` (ScreenShake now logs ~15 lines before `RUN end`); `harness.py --all --ds2 -j4` with ds2_shake x10: 10/10 passed; pitfalls.md bullet on lib-runner log steps.

## Done when
`ds2_shake` waits for the ScreenShake action before it checks the log, for example with a short `wait` or an `until` on a later state after the `until` step, or with a log step that polls. It passes 10 out of 10 times in a row under `harness.py --gate` load (-j4).
