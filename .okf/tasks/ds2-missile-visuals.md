---
type: task
title: 'DS2 REQUEST 46/47: scripted missiles'
description: 'REQUEST 47 sets a target cell and 46 animates a missile to it (232 + 75 todo lines); find the sprite that b selects and play a GemRB projectile or VVC between the two points.'
status: draft
task_state: done
parent: ds2-request-codes-rest
priority: 6
size: M
depends_on: []
verify: [ds2_missile]
touches: [tools/translate/actions.py, tools/translate/driver.py, tools/translate/core.py, tools/sprites.py, tools/build_game.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 REQUEST 46/47: scripted missiles

**Opened (agent, 2026-12-06):** from [ds2-request-codes-rest](/tasks/ds2-request-codes-rest.md); the arms are in [DS2 REQUEST codes](/reference/ds2-request-codes.md). 47 (PROJECTILE_TARGET) stores the target cells. 46 (MISSILE) flies a sprite to them, from an object or (when who = 9999) from cell a. b packs the sprite and speed digits (e.g. 1115026, 11120236). These are cutscene effects (GPL 325, 322, 137).

## Leads
- Trace ovr35+0x18CD past the digit split, and the per-match callback 0x660:0x93, down to the draw loop: find which digit picks the OJFF/BMP sprite.
- On the GemRB side, a VVC at the target (`CreateVisualEffect`) is the cheap version; a real projectile needs a PRO.

## Done when
46/47 sites with static arguments show a visual in GemRB, with a scenario.

## Result
**Result (agent, 2026-12-10):** b % 1000 is a DS2 spell record (RESOURCE.GFF `DATA`; the missile code ovr24+0x0 loads it through resident 0xb8:0x3 with GFF type `DATA`): word +0xD is the cast effect object, byte +0x10 + 8100 the missile object (Fireball 8105, Magic Missile 8109, Disintegrate 8115; rendered and checked, directional sprites). `actions.ds2_missile` plays the cast effect at the source and the missile (`D1M<obj>`, `sprites.missile_bam`) at the 47 target with `CreateVisualEffect`; the missile does not fly. Translated sites: D2RG3A GPL 89 (8 copies, Fireball → `D1M08105` at [6024.4488]) and D2RG340B GPL 312 (2, Dispel Magic → `D1E08004`); the build writes 3 missile BAMs (8105, 8109, 8111). Still TODO: GPL 87 (computed target), GPL 137 (computed spell or no 47 in the chunk). TODO delta (`tools/todo_summary.py ds2`, group REQUEST 46/47 MISSILE/PROJECTILE_TARGET): 4270 sites on main (31ce4650) → 4232 on the branch after merging main (-38; the verifier counted 4271 → 4233 before the merge), MISSILE/PROJECTILE_TARGET todo lines 68 → 29. Scenario `ds2_missile` (lib runner) passes: D2RG3A's init runs CreateVisualEffect, no "Failed to create effect". Reference rows 46/47 in [DS2 REQUEST codes](/reference/ds2-request-codes.md). Follow-up: [ds2-missile-projectile](/tasks/ds2-missile-projectile.md) (a real flying projectile).

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The task touches `tools/translate/` but its Result line leaves out the TODO-site delta that AGENTS.md:13 requires for translator tasks; add the before/after `tools/todo_summary.py ds2` totals and the group it targeted (my run: 4271 on main → 4233 on the branch, -38 sites, REQUEST 46/47 MISSILE/PROJECTILE_TARGET lines 68 → 29) to the result line, then re-verify.

- check-done-when: pass - `tools/harness.py ds2_missile` gave "scenario ds2_missile: PASS (lib runner, 0.3s, ticks 47)" with all three expects ok; the build's `D2RG3A.baf` has `CreateVisualEffect("D1M08105",[6024.4488])` and `D2RG340B.baf` has `CreateVisualEffect("D1E08004",[1704.2088])`, and `build/ds2/override` holds `D1M08105`/`D1M08109`/`D1M08111.BAM` and `D1E08004.BAM`.
- check-scenarios: pass - `ds2_missile` sets only start globals, then waits for D2RG3A's translated init script to set GF276 itself and run CreateVisualEffect (the debugmode-8 action log), and checks there is no "Failed to create effect"; it uses no raw `do` and checks no value it set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only the new file `tests/scenarios/ds2_missile.json`; no existing expect, wait or timeout changed.
- check-todo-delta: fail - AGENTS.md:13 requires the before/after `tools/todo_summary.py <game>` totals in the result line, and the task's result line has none; my own run shows DS2 at 4271 sites on main and 4233 on this branch (-38, an improvement, with MISSILE/PROJECTILE_TARGET todo lines going from 68 to 29).
- check-followups: pass - the new `.okf/tasks/ds2-missile-projectile.md` asks for a missile that really flies from source to target, which the "Done when" (a visual at static-argument sites) does not require.
