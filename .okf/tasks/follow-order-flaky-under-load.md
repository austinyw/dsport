---
type: task
title: 'Suite: follow_order times out on FTNEAR under harness.py --all -j4'
description: 'Mow does not reach the party within the UNTIL timeout when the full suite runs in parallel; the scenario passes alone.'
status: draft
task_state: done
verify: [follow_order, follow_starved]
parent: gap-teleport-return-cross-area
priority: 2
size: S
depends_on: []
touches: [tests/scenarios, tools/translate]
tags: [suite-fix, ds1, harness]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T22:15:00Z
---

# follow_order flaky under load

**Opened (agent, 2026-12-10):** from [gap-teleport-return-cross-area](/tasks/gap-teleport-return-cross-area.md).

## Context
- `harness.py --all` (-j4, 188 DS1 scenarios) on the gap-teleport-return-cross-area branch: `follow_order` failed both its run and its rerun: `UNTIL timeout: Global("FTNEAR","GLOBAL",1)`, expect "Mow walked up to the party" FAIL (2/3 expects). Runs in that worktree's `build/harness/runs/20261210-215849-follow_order` and `20261210-221010-follow_order`.
- `harness.py follow_order` alone right after: pass (rc 0). That branch does not touch FOLLOW or Mow (DS25, D1RG27); it changes storage TELEPORTs only.

## Approach
1. Compare the failing runs' logs with a passing one: how far Mow got, and the game ticks at the timeout.
2. If it is only slower walking under CPU load, give the UNTIL a tick-based wait or a larger timeout with a reason; if Mow stops following, find why.

## Justification
A flaky suite scenario blocks the finish gate for unrelated tasks.

## Done when
`follow_order` passes in three consecutive `harness.py --all` runs.

## Result
**Result (agent, 2026-12-10):** this was a real follower bug, not CPU load. Failing runs on main (13:48, 15:21, 16:00) waited the full 30 s, while passing ones reach FTNEAR 5.5-7.5 s after OR25 = 11. A position probe (`py` steps queueing `SaveObjectLocation("GLOBALMOWPOS","","DS25")`) reproduced it with only three games running, failing 1 run in 3. When Mow's first `MoveToObject` (handler 1, GPL 50@0x0001) ends early at x 1788, its trailing `SetGlobal(TL25, 3)` arms the GPL 56@0x0605 not-in-sight handler. That handler's x-column blocks (`Exists(Myself[1776.0.1824.4656])` ...; its GET_LOS exit is a TODO) match on every pass and have no `Continue()`. GemRB `Stop()`s an actor's queue when the first matching block is a new one, and the FOLLOW walk block sat last in DS25.baf, so it never ran again (L056N02 = 2115, Mow at 1788,4297 for 30 s). In passing runs the walk lasts while TL25 is still 1.

Fix: `bafbuild.follow_blocks` now goes before the handlers (after USE/LOOK): `OR = 11, OF = k, !Range(tgt, 5), OR(ActionListEmpty, FW<oid> = 1)` -> `SetGlobal(FW, 1) MoveToObject(tgt)`, plus `FW = 1` -> `SetGlobal(FW, 0) Continue()` (`core.follow_walk_var`). The walk starts only when Mow is idle, so it never cuts a handler's actions short. It then stays the first matching block for the whole walk, so no handler block cancels it. Trade-off: while a follower is out of FOLLOW range, its later handlers wait until it arrives. New scenario `follow_starved` puts Mow idle in that column with OR25 = 11, TL25 = 3: with `--prove`, main's game FAILs (1/2) and this build PASSes (2/2, 13 s). After the fix, 4 follow_order runs and 4 probe runs at -j8 all reached FTNEAR. Docs: translator-internals (Order actions), pitfalls.

**Parked (agent, 2026-12-10 23:06):** the user created `work/workers.stop` at 23:05:28, which ended the first full DS1 `--all` run (158/158 PASS so far, including follow_order, follow_clone and follow_starved, but no summary) and the `session.py gate --build` run (DS1 gate and DS2 Stage A build cut off). The code and the scenario are committed. Still to do: `session.py gate follow-order-flaky-under-load --build` (DS1 + DS2, since tools/translate changed) until "finish precheck passed", plus the task's three `--all` runs; then set `task_state: done`.

**Done (agent, 2026-12-11):** `session.py gate follow-order-flaky-under-load --build` printed "finish precheck passed" (DS1 16/16 gate scenarios incl. follow_order and follow_starved, DS2 13/13). Three consecutive DS1 `harness.py --all` runs (-j4, 195 scenarios): follow_order PASS 19 s / 19 s / 18 s, follow_starved PASS 13 s each, follow_clone PASS. Run 1 ended 194/195: `creature_spell_pick` crashed (0xC0000005) and its rerun timed out on DSBOUT = 2 (unrelated arena bout, passed in runs 2 and 3), filed [creature-spell-pick-flaky-j4](/tasks/creature-spell-pick-flaky-j4.md). Runs 2 and 3: 195/195 (bout_pacing flaky once, passed on rerun). Gate reruns on the final commit: the second ended 12/13 on DS2 (`ds2_shake` log race, unrelated, filed [ds2-shake-log-race-residual](/tasks/ds2-shake-log-race-residual.md)); the third passed DS1 and DS2.
