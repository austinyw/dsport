---
type: task
title: 'DS2: a Draxan created at Hideous stays idle'
description: 'A hostile DS2 Draxan created next to the party with the slider at Hideous (4) did nothing for 10 s; created at Balanced it fights at once. Find out why and check tactic 6 (best spell) on DS2.'
status: draft
task_state: proposed
parent: difficulty-tactical-ai-build
priority: 4
size: M
touches: [tools/dscombat.py, tools/difficulty.py, tests/scenarios/]
tags: [rules, combat, ai, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2: a Draxan created at Hideous stays idle

## Why
In [difficulty-tactical-ai-build](/tasks/difficulty-tactical-ai-build.md) the first `ds2_difficulty_tactics` draft created a hostile Draxan (`D1C00208`, spell set 7) 60 px from Player1 in D2RG32 with `Difficulty Level` already 4. For 10 s it set no spell score (every GLOBAL `DSR<id>` stayed 0), and the run log shows no attack or cast by it. Created at Balanced (2), the same Draxan attacks and casts at once, and on Hard (3) it shows tactic 1. On DS1 a set-1 caster (`D1C00014`) created at Hideous rolls at once (`difficulty_tactics`: Magic Missile 41, Melf's Acid Arrow 26). So DS2 at Hideous either stalls a creature's AI (a block that matches on every pass, e.g. in `DSDIFF` (race slot) or in DSCOMBAT's Hideous blocks: see the pitfall on always-matching first blocks), or the Draxan never gets into combat there. Players on Hideous in DS2 could face enemies that never act.

## Do
- Reproduce: the old step order is in git history of `tests/scenarios/ds2_difficulty_tactics.json` (Hideous phase first). Log which script block of the Draxan matches (DSDIFF vs DSCOMBAT), e.g. with a counter in a test copy.
- Fix the cause; then add tactic 6 (spell score = weight + 1 at Hideous) to `ds2_difficulty_tactics`.

## Done when
A DS2 caster created at Hideous fights at once, and `ds2_difficulty_tactics` checks tactic 6 on DS2.
