---
type: task
title: 'DS2: a Draxan created at Hideous stays idle'
description: 'A hostile DS2 Draxan created next to the party with the slider at Hideous (4) did nothing for 10 s; created at Balanced it fights at once. Find out why and check tactic 6 (best spell) on DS2.'
status: draft
task_state: done
parent: difficulty-tactical-ai-build
priority: 4
size: M
touches: [tools/dscombat.py, tools/difficulty.py, tests/scenarios/]
tags: [rules, combat, ai, ds2]
verify: [ds2_difficulty_tactics]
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

## Result
Done (2026-12-11): there was no stall, and nothing needed fixing. The old Hideous check (commit `8b2186bd`'s parent, scenario step "Hideous: the Draxan's spell scores are weight + 1") read `DSR009`, `DSR054`, `DSR008` … with weights `{9: 40, 54: 35, …}`. Those are spell set 4's ids (a DS2 preserver's), but the Draxan has set 7, so the check always saw 0. The git history has no step order with Hideous first. A probe on this build (`harness.py <probe> --ds2 --record`) created the Draxan at slider 4 with nothing before it. It wrote `DSR122` 0→7, `DSR151` 28→41, `DSR199` 37→52 and `DSR120` 35→41: a random roll, then the tactic-6 block in the same pass sets weight + 1. It then picked Flame Strike (`DSPICK` 199), stepped back (`DSTSTP` 1), aimed at a cluster (`DSTAIM` 1) and cast it (`DSC199` 1). It rolled again on the next round.
`ds2_difficulty_tactics` now ends with a Hideous phase: kill the first Draxan, reset `DSC`/`DSR` for set 7's castable spells (Entangle 120 w40, Magic Stone 122 w6, Dispel Magic 151 w40, Flame Strike 199 w51; `dscombat.weights('ds2')`), create a new Draxan at slider 4, wait up to 20 s for a cast, then check each score is 0 or weight + 1. Run on this build: PASS in 62 s. Balanced DSTWND 0; Hard DSTWND 1 (Player1 200 → 146 HP). Hideous: created at t=49.5 s, cast at t=58.5 s (`{199: 1}`), scores `{120: 41, 122: 7, 151: 41, 199: 52}`.
