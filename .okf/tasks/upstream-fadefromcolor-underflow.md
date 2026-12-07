---
type: task
title: 'Upstream GemRB bug: GlobalTimer::DoFadeStep FadeFromColor typo and unsigned underflow freeze'
description: 'In GemRB GlobalTimer::DoFadeStep, the fadeFromCounter < fadeFromMax branch clamps fadeToCounter by typo instead of fadeFromCounter; under a frame hitch (count > fadeFromMax), fadeFromCounter overshoots and then underflows unsigned tick_t, leaving IsFading() true forever and permanently freezing game scripts.'
status: draft
task_state: open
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
