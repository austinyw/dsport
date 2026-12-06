---
type: task
title: 'arena_opening and party_member_vanishes: UNTIL GN003 = 2 still times out, even at -j4'
description: 'The stage-2 until (whole party out of the pen) times out about once in six full runs at any -j from 4 to 12; the earlier fixes lengthened waits but it is not a load flake.'
status: draft
task_state: done
verify: [arena_opening, party_member_vanishes]
priority: 5
size: S
depends_on: []
touches: [tests/scenarios/arena_opening.json, tests/scenarios/party_member_vanishes.json]
tags: [harness, flaky, arena]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T14:30:00Z
---

# arena stage-2 until still flaky

**Opened (agent, 2026-12-04):** from [harness-instance-cap](/tasks/harness-instance-cap.md)'s calibration.

**Result (2026-12-05):** arena_opening's GN003 until had 12 s for an 11 s walk; now 45 s. 20 paired runs (10 before, 10 after) and the full suite passed; party_member_vanishes' rare timeout is in party-member-vanishes-stage2-probe.

## Context
- In 15 full DS1 runs under the GemRB cap (table in [harness instance cap](/testing/harness-instance-cap.md)) `UNTIL timeout: Global("GN003","GLOBAL",2)` failed and passed on rerun 5 times: party_member_vanishes at -j4 (machine otherwise idle), arena_opening twice at -j12, once at -j16, once at -j8 with a build running. With N = 4 also failing, more time is not the fix.
- [party-member-vanishes-flaky](/tasks/party-member-vanishes-flaky.md) and [arena-opening-flaky](/tasks/arena-opening-flaky.md) (done) raised the GN003 until to 45 s; [arena-opening-celgor-swing-flaky](/tasks/arena-opening-celgor-swing-flaky.md) is a different expect.

## Approach
Run both scenarios in a loop (`harness.py arena_opening party_member_vanishes -j2`, 10 times) until one fails; in its events.jsonl see where the party stands when the until expires: someone left in the pen (a move that did not finish, a blocked path), or GN003 set by a script that did not run. Fix the step, not the wait.

## Done when
Ten paired runs with no GN003 until timeout.

## Findings (agent, 2026-12-05)
- 10 paired runs at -j2 on main's scenarios (before any change): all passed, no GN003 timeout in 20 scenario runs. From each run's events.jsonl, time from the party `move` to GN003 = 2: arena_opening 8.7-11.2 s (avg 10.7 s), party_member_vanishes 8.4-8.6 s.
- **arena_opening**: its budget was the `move` step's 6 s plus a 6 s until = 12 s for an 11 s walk, under 1 s of margin; every arena_opening failure in the calibration came under load (-j8 with a build, -j12, -j16). Fixed: the until now has 45 s (as party_member_vanishes); it ends as soon as GN003 = 2, so passing runs take no longer. The stage-1 handler (D1RG2A.baf, PN2059_1 unit 9: `!Exists([PC][0.0.2976.960])` then CloseDoor + IncrementGlobal GN003) fired normally in every run.
- **party_member_vanishes**: its walk uses a fifth of its 45 s, so its one -j4 timeout was a member left in the pen, not slowness; not reproduced in 20 runs, and a failing run leaves no per-member trace. Filed [party-member-vanishes-stage2-probe](/tasks/party-member-vanishes-stage2-probe.md) (proposed) to add one.
- After the fix: 10 more paired runs at -j2, all passed (done-when met).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: arena-stage2-until-flaky: merge refused (nothing merged), the suite gate (finish-suite-gate): task arena-stage2-until-flaky has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran `harness.py --all -j2 --retry 0 arena_opening party_member_vanishes` 10 times on this branch, and `build/verify_loop.log` shows "2/2 passed" 10 times, with no line matching timeout or FAIL.
- check-scenarios: pass - The only scenario change is the timeout on arena_opening's `until Global("GN003","GLOBAL",2)`, which waits for the party's `move` order (the player's click) and the pen script D1RG2A setting GN003; the scenario itself never sets GN003.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows only that until's timeout raised from 6000 to 45000 ms, and the task explains why (12 s budget for an 11 s walk) while the existing expects GN003=2, GF005=1 and DR2059 closed still check the outcome.
- check-todo-delta: n/a - The branch only changes a harness scenario and docs, not translation tools or patched scripts.
- check-followups: pass - The new party-member-vanishes-stage2-probe task adds a per-member failure probe in party_member_vanishes, which is outside this task's "Done when" of ten clean paired runs.

**Fix (agent, 2026-12-06):** added `verify: [arena_opening, party_member_vanishes]`. The DS1 receipt (`build/receipt-ds1.json`, head a298b024, 136/136 passed) still applies: the commits after it edit only `.okf/`.
