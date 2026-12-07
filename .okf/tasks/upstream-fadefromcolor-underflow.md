---
type: task
title: 'Upstream GemRB bug: GlobalTimer::DoFadeStep FadeFromColor typo and unsigned underflow freeze'
description: 'In GemRB GlobalTimer::DoFadeStep, the fadeFromCounter < fadeFromMax branch clamps fadeToCounter by typo instead of fadeFromCounter; under a frame hitch (count > fadeFromMax), fadeFromCounter overshoots and then underflows unsigned tick_t, leaving IsFading() true forever and permanently freezing game scripts.'
status: draft
task_state: done
verify_none: 'upstream GemRB C++ PR work in gemrb-wt/pr-fadefromcolor-underflow (no dsport build inputs changed); verified on stock BG:EE before/after, clang-format 17, upstream_check.py lint, and ctest 283/283'
result: '2 signed commits on pr-fadefromcolor-underflow (3751e2567 DoFadeStep clamp, b24d77387 Update startTime); stock BG:EE repro fixed (pacing 1.922s->5.000s, hitch freeze->resumes), clang-format 17 + lint clean, ctest 283/283; filed upstream-fadefromcolor-underflow-submit and ship-fadefromcolor-underflow'
priority: 5
size: S
parent: ds2-request-codes-rest
depends_on: []
touches: []
tags: [upstream, gemrb, bug]
generated:
  by: antigravity/gemini
  at: 2026-12-06T13:05:00Z
---

# Upstream GemRB bug: GlobalTimer::DoFadeStep FadeFromColor typo and unsigned underflow freeze

**Opened (agent, 2026-12-06):** discovered while debugging `ds2_shake` in [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md), where `D2RG38`'s area init (`FadeFromColor([20.0],0)`) permanently froze all game scripts whenever a frame hitch > 1.3 s occurred.

## Cause
In `gemrb/core/GlobalTimer.cpp` (0.9.5 `:234-249`, upstream master `:218-233`):
```cpp
	else if (fadeFromCounter != fadeFromMax) {
		if (fadeFromCounter > fadeFromMax) {
			fadeFromCounter -= count;          // unsigned underflow if count > fadeFromCounter
			if (fadeFromCounter < fadeFromMax) {
				fadeFromCounter = fadeFromMax;
				fadeFromFactor = 1;
			}
		} else {
			fadeFromCounter += count;
			if (fadeToCounter > fadeFromMax) { // typo: should be fadeFromCounter
				fadeToCounter = fadeFromMax;   // typo: should be fadeFromCounter
				fadeToFactor = 1;              // typo: should be fadeFromFactor
			}
		}
```
Additionally, `GlobalTimer::Update()` returns `false` while `IsFading()` (0.9.5 `:173-180`) without updating `startTime = thisTime`, so `count` grows monotonically across ticks. If a frame hitch yields `count > fadeFromMax`, `fadeFromCounter` overshoots `fadeFromMax` (unclamped due to the typo), then on the next tick `fadeFromCounter -= count` underflows unsigned `tick_t` to `~UINT32_MAX`, leaving `IsFading()` permanently `true` and blocking `Game::UpdateScripts()` forever.

## Answer (user, 2026-12-07)
**Both:** an upstream PR (two-task shape: this work task, then an `upstream-fadefromcolor-underflow-submit`), and a cherry-pick onto `ship` with an `ship-install` rebuild once the fix is committed (needs-quiet, as [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md)). It passes the upstream scope rule: the port's `ds2_shake` hit it.

## Question for the user (answered above)
Do you want an upstream GemRB PR for this (`gemrb/core/GlobalTimer.cpp`), or also a cherry-pick into `ship`?

## Result (2026-12-07)
- Branch `pr-fadefromcolor-underflow` in `D:\Downloads\gemrb\gemrb-wt\pr-fadefromcolor-underflow` (based on `upstream/master` `26e6e4401`), 2 signed commits:
  - `3751e2567` `GlobalTimer::DoFadeStep: clamp fadeFromCounter instead of fadeToCounter`
  - `b24d77387` `GlobalTimer::Update: update startTime while fading or shaking`
- Stock BG:EE before/after verification (`build/fade_probe.py`):
  - Before (`26e6e4401`): `FadeFromColor([60.0],0)` pacing `1.922s`; `FadeFromColor([20.0],0)` + two 1.5 s hitches permanently froze `GameTime=2101` (`delta=0` for 5+ s).
  - After (`b24d77387`): `FadeFromColor([60.0],0)` pacing `5.000s`; `FadeFromColor([20.0],0)` + two 1.5 s hitches resumed immediately (`GameTime=2102..2106`, `delta=1..5`).
- Checks: `clang-format` 17 clean (`<replacements>` empty), `tools/upstream_check.py lint` 0 findings, `gemrb_build.py ... -DUSE_TESTS=ON` + `--only test` 283/283 passed. (Self-reviewed `git log -p upstream/master..`; Antigravity has no `/code-review medium` slash command.)
- Texts written: `D:\Downloads\gemrb\pr-text\issue-fadefromcolor-underflow.md` and `D:\Downloads\gemrb\pr-text\pr-fadefromcolor-underflow.md`.
- Follow-ups filed: [upstream-fadefromcolor-underflow-submit](/tasks/upstream-fadefromcolor-underflow-submit.md) (`needs-user`) and [ship-fadefromcolor-underflow](/tasks/ship-fadefromcolor-underflow.md) (`open`, `needs-quiet`).
