---
type: task
title: 'DS2: ds2_allegiance fails on the full build (Prosser not NEUTRAL, crash after party wipe)'
description: 'On a full build_ds2.py ab build, ds2_allegiance fails 5/6 twice: Prosser 62 is not NEUTRAL after the area script SET_ALLEGIANCE(62, 1), the Fire Drake kills the party and GemRB exits with an access violation (0xC0000005) and no done event.'
status: draft
task_state: in-progress
priority: 2
size: S
depends_on: []
touches: [tests/scenarios/ds2_allegiance.json, tools/translate]
tags: [ds2, harness, crash]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T11:30:00-05:00
---

# DS2: ds2_allegiance fails on the full build

**Opened (agent, 2026-12-04):** from [ds2-main-build-baseline](/tasks/ds2-main-build-baseline.md).

## Context
- First full DS2 baseline (`build_ds2.py ab`, `harness.py --all --ds2`, 2026-12-04): 14/17 passed. `ds2_allegiance` failed in both the first run and the rerun.
- Failing expect: `Prosser 62 (built ALLY from allegiance 4) is NEUTRAL: the area script's SET_ALLEGIANCE(62, 1)`. [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md) (done) made it pass, probably on a one-region build; check whether the full build changes the D2RG3E area script or the object ids (as with [ds2-death-give-handler-id](/tasks/ds2-death-give-handler-id.md)).
- The Fire Drake then kills Zontorra and Terrannus, and GemRB ends with exit code 3221225477 (access violation), no done event. The log ends in repeated `Couldn't find 'fatigmod.2da'`. A crash on a party wipe would be a separate bug: get a dump (pitfalls: attach cdb to the run's gemrb.exe).

## Done when
`ds2_allegiance` passes 6/6 on a full `build_ds2.py ab` build, and the crash has its own task if it is not caused by the scenario.
