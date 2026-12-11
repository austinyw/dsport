---
type: task
title: 'Monster psionics: power check, half cost on a fail, and the range test'
description: 'DSCOMBAT pays a monster power in full and walks into range; DS rolls the power check (d20 <= score, rank 1; a fail pays half and does nothing) and uses the draw only if the target is already within the power range.'
status: draft
task_state: done
parent: creature-psionic-use
priority: 6
size: S
touches: [tools/dscombat.py, gemrb/baf/DSCOMBAT.baf, tests/scenarios]
tags: [ds1, combat, psionics]
verify: [creature_psionic_check_range, creature_psionic_psurlon, creature_psionic_invisible]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T07:00:00Z
---

# Monster psionics: power check, half cost on a fail, and the range test

**Proposed (agent, 2026-12-10)** by [creature-psionic-use](/tasks/creature-psionic-use.md).

## Why
[DS1 psionics](/gameplay/psionics.md) "Monster use (AI)": the port's `dscombat.psi_blocks` casts every drawn power the pool pays, in full, and `SpellNoDecRES` walks to the SPL range. DS (`6698:0280`, `6698:0CED`) rolls d20 against score = ability + modifier + rank − 1 (a monster's rank is 1; 20 fails, 1 succeeds): a fail pays half the cost and has no effect. And DS uses the draw only when the target is in line of sight and within the power's range (`8BEB:0850`), otherwise drops it. Monsters therefore use powers more often and from further away than in DS1.

## Do
- Per power in the sets, the score byte (ability + signed modifier) from the DS1 power records; in DSCOMBAT a roll block (`SetGlobalRandom` d20) and a check against the caster's ability (`CheckStat`), failing: pay half, no cast.
- Gate each cast block with `Range(NearestEnemyOf(Myself), n)` for the power's range (search-map cells, like `TOUCH_RANGE`).
- Scenario: a Psurlon far beyond Psychic Crush's range draws nothing usable; failed checks pay half (pool readout).

## Done when
The scenario passes; all scenarios pass.

## Result (2026-12-11)
**Result:** work done and verified; merge blocked by the suite gate (see "Open question"). The draw now also rolls the d20 (`DSPSR`); the monster's GENERAL init script (`dscombat.psi_check_blocks`, appended by `actors.psi_script`, runs before DSCOMBAT in the same pass) sets `DSPSF` 1/2 by `CheckStatLT(Myself, roll − mod, <ability stat>)` (20 fails, 1 passes; `PSI_CHECK` checked against `pregens.psi_costs`). DSCOMBAT's use blocks need `DSPSF` 1; new fail blocks pay `cost // 2` and count `DSF<id>` / `DSFAILS`, casting nothing. Every targeted power's blocks carry `Range(NearestEnemyOf(Myself), ie_range)` (reach: `TOUCH_RANGE`). GLOBAL `DSPSFORCE` (DSHarness, from `psi_check`, default 1) keeps other scenarios fixed.
- `dscombat.py --selftest` ok: simulates the check blocks for every set, slot, roll 1-20 and score 3-25 against the rule, plus forcing; checks every targeted use/fail block has its Range.
- Scenario `creature_psionic_check_range` PASS 7/7 (forced fails, pool 10 → exactly `DSF161` 2, `DSU161` 0; then forced pass → a cast); `--prove`: main FAIL 5/7, this build PASS. `creature_psionic_psurlon` 6/6 and `creature_psionic_invisible` 3/3 still pass.
- Range test: not observable in a scenario. Every DS1 monster power's range (45..150 search units) is beyond GemRB's sight, so a seen target is always in range; only the reach (Life Draining, already gated) bites. Covered by the selftest only (psionics.md "Monster use (AI)").

## Open question (needs-user, 2026-12-11)
`session.py gate creature-psionic-check-range --build` (commit 33c51a3c): DS2 receipt PASS; DS1 receipt fails only on `count_creatures_cap` (expects 1/3: "GPL 200@0x05ad: count 0 + 6 spawned", "the gladiators (object 150) were created"; failed + rerun). That scenario already fails on main: `session.py start` printed BASELINE "failing on main: count_creatures_cap, ..." for game 2bb8e60c (this branch's fork). It is the needs-user task [baseline-regression-2026-12-11-1](/tasks/baseline-regression-2026-12-11-1.md), and this branch does not touch spawning or GPL counts. The other 17 of the 18 DS1 gate scenarios pass, the 3 psionic ones among them.
- Tried: commit `count_creatures_cap` to `tests/quarantine.json`, naming baseline-regression-2026-12-11-1 (task-workflow.md "Flaky quarantine": a session or the user may). The auto-mode classifier refused that edit as undermining oversight, so the call is yours.
- **Decide:** (a) quarantine `count_creatures_cap` on main (or let this branch do it), then rerun `session.py gate creature-psionic-check-range --build` in this worktree and finish; (b) fix baseline-regression-2026-12-11-1 first, then gate and finish this branch; or (c) `session.py finish creature-psionic-check-range --force "<reason>"` (only you may).

Reopened by the user (2026-12-11 09:10): the gate failures came from the overnight full disk and memory pressure, and main has since merged the fix for the three DS1 scenarios (count_creatures_cap, lever_guards, set_door). Option (b): merge main, rerun `session.py gate creature-psionic-check-range --build` here, and set `task_state: done` once it passes. No quarantine and no --force.

**Result (2026-12-11, after the reopen):** merged main (96c242ce); `session.py gate creature-psionic-check-range --build` passed for DS1 and DS2 and printed "finish precheck passed" (count_creatures_cap now passes on DS1).

## Finish

### Finish refusal 1 (2026-12-11)

Reason: /index.md REFUSED conflict tools/actors.py REFUSED conflict tools/dscombat.py creature-psionic-check-range: merge conflict in .okf/tasks/index.md, tools/actors.py, tools/dscombat.py: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging .okf/tasks/index.md CONFLICT (content): Merge conflict in .okf/tasks/index.md Auto-merging tools/actors.py CONFLICT (content): Merge conflict in tools/actors.py Auto-merging tools/dscombat.py CONFLICT (content): Merge conflict in tools/dscombat.py Automatic merge failed; fix conflicts and then commit the result.

**Result (2026-12-11, after the finish conflict):** merged main again (1e600cb6; actors.py imports both dscombat and spells, the dscombat selftest keeps main's MONS power blocks and counts 2 blocks per psionic touch power); `session.py gate creature-psionic-check-range --build` passed DS1 17/17 and DS2 12/12 and printed "finish precheck passed".
