---
type: task
title: 'DS2: ds2_allegiance fails on the full build (Prosser not NEUTRAL, crash after party wipe)'
description: 'On a full build_ds2.py ab build, ds2_allegiance fails 5/6 twice: Prosser 62 is not NEUTRAL after the area script SET_ALLEGIANCE(62, 1), the Fire Drake kills the party and GemRB exits with an access violation (0xC0000005) and no done event.'
status: draft
task_state: done
priority: 2
size: S
depends_on: []
touches: [tests/scenarios/ds2_allegiance.json, tools/translate]
tags: [ds2, harness, crash]
verify: [ds2_allegiance]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T11:30:00-05:00
---

# DS2: ds2_allegiance fails on the full build

**Result (2026-12-05):** two separate causes, neither a translator bug.
- **Prosser:** in the full build every `ChangeEnemyAlly("DS62",128)` in D2RG3E's init (MAS 62) sits behind
  story flags (GF412/GF423 non-zero and more). The one-region pass on [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md)
  came before d43be79 translated bit tests on globals, when those conditions were dropped. The scenario now
  seeds the shortest story path with `pre_globals` `{"GN098": 16384, "GF412": 1}`: the fresh entry (block at
  `PD2RG3E` 0 -> 19), bit 16384 of GN098 resumes at `PD2RG3E` 1, and with GF412 != 0 (GF478/423/480/481/482 = 0)
  Prosser turns NEUTRAL.
- **Crash:** the known `Game::GetPC(slot, onlyAlive)` engine bug ([ds2-pc-death-crash](/tasks/ds2-pc-death-crash.md),
  fix waiting in [ship-getpc-onlyalive](/tasks/ship-getpc-onlyalive.md)): with `DS_GEMRB` = the
  `test-getpc-onlyalive-install` the old 4-PC scenario passed 10/10. The scenario now runs with `"party": 0`
  (Jora alone), so no dead PC sits ahead of a living one; it passes 10/10 on the default `ship-install`.
  Jora still dies at the end (20 HP); the death window error that follows is [ds-party-death-screen](/tasks/ds-party-death-screen.md).
- Found on the way: area init scripts are not scanned for RANGE mirrors, so `DSRG72_897` is never kept:
  [ds2-range-mirror-init-readers](/tasks/ds2-range-mirror-init-readers.md) (proposed).

**Opened (agent, 2026-12-04):** from [ds2-main-build-baseline](/tasks/ds2-main-build-baseline.md).

## Context
- First full DS2 baseline (`build_ds2.py ab`, `harness.py --all --ds2`, 2026-12-04): 14/17 passed. `ds2_allegiance` failed in both the first run and the rerun.
- Failing expect: `Prosser 62 (built ALLY from allegiance 4) is NEUTRAL: the area script's SET_ALLEGIANCE(62, 1)`. [ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md) (done) made it pass, probably on a one-region build; check whether the full build changes the D2RG3E area script or the object ids (as with [ds2-death-give-handler-id](/tasks/ds2-death-give-handler-id.md)).
- The Fire Drake then kills Zontorra and Terrannus, and GemRB ends with exit code 3221225477 (access violation), no done event. The log ends in repeated `Couldn't find 'fatigmod.2da'`. A crash on a party wipe would be a separate bug: get a dump (pitfalls: attach cdb to the run's gemrb.exe).

## Done when
`ds2_allegiance` passes 6/6 on a full `build_ds2.py ab` build, and the crash has its own task if it is not caused by the scenario.
