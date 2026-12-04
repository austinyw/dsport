---
type: task
title: 'DS2 unplaced USE handlers: fix death_compared COMPARE depth and stale death/fight-over latches'
description: 'bafbuild.death_compared breaks on EXIT_GPL inside COMPARE/CMPEND, and death/fight-over global latches can misfire across regions or prior deaths.'
status: draft
task_state: open
priority: 5
size: S
depends_on: []
touches: [tools/translate/bafbuild.py]
tags: [translation, ds2, bug, audit]
generated:
  by: antigravity/gemini
  at: 2026-12-03T23:01:00Z
---

# DS2 unplaced USE handlers: fix death_compared COMPARE depth and stale death/fight-over latches

## Goal
Fix two edge-case bugs in `tools/translate/bafbuild.py` from `ds2-unplaced-use-triggers` (`192652c`) and `ds2-death-handler-give` (`05fc39e`):
1. **`death_compared` stops early on `EXIT_GPL` inside `COMPARE`/`CMPEND`** (`tools/translate/bafbuild.py:1123-1134`): `depth` only increments/decrements on `IF`/`ENDIF` (`depth += {'IF': 1, 'ENDIF': -1}.get(ins.name, 0)`), not `COMPARE`/`CMPEND`. An early `EXIT_GPL` inside an `IFCOMPARE` arm therefore sees `depth == 0`, breaks out of the loop, and drops all subsequent `IFCOMPARE` arms.
2. **Stale death and fight-over latches**:
   - Death handler copies fire on `GlobalsGT("SPRITE_IS_DEAD<name>", "DH<ch>_<off>_<n>")` (`bafbuild.py:1874-1875`). Because `DH...` starts at `0` while `SPRITE_IS_DEAD` is global across the playthrough, if object `n` died before `TU2976` was registered (or in another region), registering the death handler later will immediately fire it for the old death.
   - `DSFIGHT` (`fight_over_blocks`, `bafbuild.py:1089-1099`) is a single global only reset in areas that have a fight-over handler, so fleeing a fight to another region can leave `DSFIGHT = 1` and trigger a different area's fight-over handler on arrival.

## Context
- Filed from [review-claude-work-gemini](/tasks/review-claude-work-gemini.md).

## Approach
- Include `COMPARE: 1, CMPEND: -1` in `death_compared`'s `depth` tracking.
- Check whether any DS2 death handler compares a creature that can die before registration or in multiple regions, and whether `DSFIGHT` should be scoped per-area (or cleared on area entry) and `DH...` synced on handler registration if needed.

## Done when
- `death_compared` handles `EXIT_GPL` inside `COMPARE`/`CMPEND` blocks, and stale-latch behaviour for `DS2_DEATH` / `DS2_FIGHT_OVER` is resolved or guarded.

## Depends on
- None
