---
type: task
title: 'Suite: creature_spell_pick crashes or times out on DSBOUT = 2 under harness.py --all -j4'
description: 'In parallel runs the arena bout scenario sometimes crashes at start (0xC0000005) or the bout does not end within the UNTIL timeout.'
status: draft
task_state: done
parent: follow-order-flaky-under-load
priority: 3
size: S
depends_on: []
touches: [tests/scenarios]
tags: [ds1, harness]
verify: [creature_spell_pick, bout_pacing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T02:20:00Z
---

# creature_spell_pick flaky under load

**Opened (agent, 2026-12-11):** from [follow-order-flaky-under-load](/tasks/follow-order-flaky-under-load.md).

## Context
- Run 1 of 3 `harness.py --all` (-j4, 195 DS1 scenarios) in the follow-order-flaky-under-load worktree: `creature_spell_pick` FAILed in parallel with `no done event (crash? exit code 3221225477)` after 1 s (`build/harness/runs/20261211-012153-creature_spell_pick`), and its rerun FAILed on `UNTIL timeout: Global("DSBOUT","GLOBAL",2)` after 160 s, 84 attacks logged (`20261211-013828-creature_spell_pick`). Runs 2 and 3 passed it.
- Older notes call it flaky too (bout-pacing-seeded, finish-suite-gate, harness-aim-view-position, ds2-faction-infighting, where finish refused the merge over it). No open task tracks it.

## Approach
1. Read the crash run's `run.log` for where GemRB died (startup vs. first steps).
2. For the timeout: count casts and HP over the bout; check whether the dice (rng_seed in the report) leave both fighters missing for 160 s, and if so pin or tick-base the wait as bout_pacing did.

## Justification
A suite scenario that fails twice in a row blocks the finish gate for unrelated tasks.

## Done when
`creature_spell_pick` passes in three consecutive `harness.py --all` runs, or the crash has its own task with a cause.

## Result
**Done (agent, 2026-12-11):** the failures were dice, not the spell pick. Main's run archive (`build/harness/runs/*creature_spell_pick`, 2026-12-05..07) had 4 FAILs where a fast bout left Celgor 1-2 casts (`{28: 1}`, `{59: 1, 28: 1}`, `{28: 1, 46: 1}` x2), and the 2026-12-11 timeout was a bout that did not end in 150 s. The scenario now raises the rampager (DS171) and Celgor (DS296) to 999 HP right after the bout starts (as bout_pacing's window does) and waits, instead of for `DSBOUT = 2`, until Celgor has cast 3 kinds of spell (10 `OR(3)` clauses over `DSC009/019/028/046/059`; at most 6 casts, since Fireball x3 + Ice Storm x2 are only 2 kinds); the py assertions are unchanged. The bout's own end stays covered by bout_pacing.
- Evidence: 4 parallel copies + bout_pacing at -j4: 5/5 PASS, casts `{59,28,46}` x3, `{59,46,9}`. Three consecutive `harness.py --all -j4` runs (203 DS1 scenarios): creature_spell_pick PASS 42 s / 49 s / 30 s, casts `{59:1, 28:1, 46:2}`, `{59:1, 28:3, 46:2}`, `{59:1, 46:1, 9:1}`. Each run ended 200/203: count_creatures_cap, lever_guards, set_door, main's known regression ([baseline-regression-2026-12-11-1](/tasks/baseline-regression-2026-12-11-1.md)); run 3's other first-pass failures passed on rerun.
- The 1 s startup crash (0xC0000005) did not recur in these 7 runs, and its run folder was removed with the follow-order worktree, so it has no evidence to file a task on; it was not specific to this scenario (it died before the first step).

## Finish

### Finish refusal 1 (2026-12-11)

Reason: gate-failed rerun still failed: ds1:count_creatures_cap, ds1:lever_guards, ds1:set_door

**Resolved (agent, 2026-12-11):** refusal 1 came from the old full-suite gate tripping on main's known regression ([baseline-regression-2026-12-11-1](/tasks/baseline-regression-2026-12-11-1.md)), not this branch. After merging main (targeted gate), `session.py gate creature-spell-pick-flaky-j4 --build` on the first try died in the DS1 build with `MemoryError` while other workers were building (same as baseline-regression-2026-12-11-1); the retry built DS1 and passed 16/16 (creature_spell_pick PASS 26 s, bout_pacing PASS 40 s) and printed "finish precheck passed".

### After verifier fail 1 (agent, 2026-12-11, parked)
- Merged main (branch diff is again only `creature_spell_pick.json` + this file), rebuilt DS1 (a PowerShell `*>` redirect of the build ran PowerShell itself out of memory, exit 82; the same build from Bash passed), then ran `harness.py --all -j4` three times in a row (`build/rerun_all{1,2,3}.log`):
  - run 1: 214/214 passed in 1133 s, creature_spell_pick PASS 41 s (scroll_spell_summons failed in parallel, passed on rerun).
  - run 2: 214/214 passed in 1113 s, creature_spell_pick PASS 33 s.
  - run 3: creature_spell_pick PASS 27 s, then the run was killed after 134 results when the user put back `work/workers.stop` (12:55); harness_aim_creature_walking had FAILed at 12:50 ("dialog did not start"), filed as [harness-aim-creature-walking-flaky-j4](/tasks/harness-aim-creature-walking-flaky-j4.md).
- Still to do once `work/workers.stop` is gone: `session.py gate creature-spell-pick-flaky-j4 --build` on the final commit, then set `task_state: done` again. With the earlier three full runs, creature_spell_pick has now passed 6 suite runs in a row at -j4.

### Resumed (agent, 2026-12-11)
- `work/workers.stop` is gone; merged main again (branch diff: `creature_spell_pick.json`, this file, the proposed harness-aim follow-up) and ran `session.py gate creature-spell-pick-flaky-j4 --build` on the final commit (result below). The verifier's three `harness.py --all -j4` runs can now go ahead.

## Verifier

### Verifier fail 1 (2026-12-11)

Reasons: The "Done when" line (three consecutive `harness.py --all` runs with `creature_spell_pick` passing) could not be checked independently, because the user's `work/workers.stop` flag killed my first suite run partway through and blocks all further runs. This is not a defect found in the branch, and the scenario change looks right on reading. Rerun this verification (three `harness.py --all -j4` runs) after the user removes `work/workers.stop`, and pass the task if `creature_spell_pick` passes in all three.

- check-done-when: fail - My first `harness.py --all -j4` run had `PASS creature_spell_pick 42s` but was killed partway through (`build/verify_all1.log` stops at `tavern_drinks_teaquetzl`), runs 2 and 3 wrote empty logs, and `work/workers.stop` (still present) blocks reruns, so I could not show three consecutive passing suite runs.
- check-scenarios: pass - The changed `creature_spell_pick` still starts the bout through the real dialog (`dialog S002E051` + `continue`), and its expects read the `DSC*` globals that Celgor's translated spell-pick scripts write; the only scenario-set values are the fighters' HP, which no expect reads back.
- check-loosened: pass - The removed `until DSBOUT=2` wait (150 s) is replaced by an `until` on 3 cast kinds with the same 150 s timeout, the py assertions are unchanged, and the task says the bout's end is now covered by `bout_pacing`, which is in its `verify:` list.
- check-todo-delta: n/a - Not a translator task: the diff touches only `tests/scenarios/creature_spell_pick.json` and the task file.
- check-followups: n/a - The only file this branch changes under `.okf/tasks/` is the task file itself, so it files no follow-up tasks.
