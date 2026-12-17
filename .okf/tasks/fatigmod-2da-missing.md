---
type: task
title: 'GemRB looks for a missing fatigmod.2da thousands of times a run'
description: 'Every DS1 harness run logs "Couldn''t find ''fatigmod.2da''" 2000-7700 times (scroll_spell_self 2188, scroll_spell_summons 7660); ship a table or find why it is looked up again and again.'
status: draft
task_state: done
parent: ds1-scroll-spell-scenarios
priority: 4
size: S
touches: [gemrb/override/fatigmod.2da, tests/scenarios/fatigmod_no_error.json, .okf/engine/gemrb-facts.md]
verify: [fatigmod_no_error]
tags: [logs, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# GemRB looks for a missing fatigmod.2da thousands of times a run

## Context
Found in [ds1-scroll-spell-scenarios](/tasks/ds1-scroll-spell-scenarios.md): the run logs of `scroll_spell_self` (2188 lines) and `scroll_spell_summons` (7660 of 8093 lines) are mostly `[ResourceManager/ERROR]: Couldn't find 'fatigmod.2da'.` The DS2 full build's crash log also ended in them ([ds2-allegiance-full-build](/tasks/ds2-allegiance-full-build.md)). GemRB reads the table for its fatigue penalties; with no table it retries on each lookup. The noise hides real errors in the logs and costs file lookups each tick.

## Approach
Grep `gemrb-facts.md`, then the GemRB source, for where `fatigmod` is loaded (likely per actor stat refresh). Decide with the DS rules (DS1 has no fatigue as far as known) whether to ship a neutral `fatigmod.2da` (no penalty) from the build, like `damage.2da` in `spells.write`.

## Done when
A DS1 run log has no `fatigmod.2da` errors and fatigue changes nothing it did not before.

**Result (2026-12-14):** Shipped neutral `gemrb/override/fatigmod.2da` (row `0 -> 0`, default `0`, copied into both DS1 and DS2 builds by Stage B) so GemRB's `Actor::RefreshEffects` -> `ResolveStatBonus(this, "fatigue")` (`Actor.cpp:3158`, `Interface.cpp:4185`) caches the table once instead of logging `Couldn't find 'fatigmod.2da'` on every actor refresh; documented in `.okf/engine/gemrb-facts.md` and proved with `fatigmod_no_error` (0 missing-table errors, high fatigue applies no `IE_LUCK` penalty).
