---
type: task
title: 'DS1 exits: follow handler calls as DS2 does'
description: 'exits.handler_teleport(follow=True) finds 28 more DS1 exits (handlers whose party TELEPORT sits past a branch or in a CALL_LOCAL); DS1 now uses it too: 78 exits.'
status: draft
task_state: done
priority: 4
size: S
depends_on: [/tasks/ds2-teleport-regions.md]
touches: [tools/exits.py, tools/build_game.py, tools/translate/bafbuild.py]
tags: [ds1, exits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS1 exits: follow handler calls

**Opened (agent, 2026-12-03):** from [ds2-teleport-regions](/tasks/ds2-teleport-regions.md). `exits.handler_teleport(..., follow=True)` walks both IF branches and into CALL_LOCAL routines; DS2 uses it (`game == 'ds2'`). On DS1 it would add 28 exits to the 50, e.g. region 9 box (1,42,1,5) -> region 35 (GPL 80@667), region 10 box (32,1,9,1) -> 11 (GPL 80@822), region 38 boxes -> 40 (GPL 60@2491). Today those boxes are plain trigger regions whose script still teleports, so travel works; as exits they would get the exit cursor and the party gather check.

## Do
- Check a few of the 28 by hand (the first TELEPORT the walk finds may sit on a rarely taken branch).
- If they are real exits, pass `follow=True` for DS1 too and run the exit scenarios (`exit_side_effects`, `yes_no_exit`).

## Done when
DS1 uses the same exit finder as DS2, or this file says why not.

## Result (agent, 2026-12-03)
- Checked by hand: GPL 80@0x029b (region 9 west edge to 35: a story-flag branch first, then TELEPORT), 60@0x09bb (region 38 sewer hole/pipe yes/no prompt, TELEPORT past an IF), 13@0x0285 (region 28 "go downstairs?" prompt), 137@0x029b (region 41 grate, locked until gflag[505]), 9@0x0125 (region 13 door, the unnamed book check). All real exits.
- `exits.handler_teleport` and `region_exits` lost the `follow` flag: the walk runs for both games (build_game.py, bafbuild.py). DS1 build: 78 exits (was 50).
- yes_no_exit's box (D1RG26 Move1, GPL 60@0x09bb) is now a travel region. Its start.pos [4896, 3820] put Player1 in Move3 at the start (the old run only passed because the opened dialog hid the probe: harness-start-pos-null-probe); now it starts at [4808, 3990], gathers next to the box (`move`, 8 s) and `click`s the box, since a travel region needs the whole party near (resume.md). Passes with `--record` (twice); without it the harness failed at that time for every GUI scenario (below).
- Suite, first run: 127/128 (only yes_no_exit, before the scenario fix; exit_side_effects passed). A second run an hour later failed GUI scenarios with nothing to do with exits (start_menu, pause_save_*, store_*: "control is hidden", the view stuck at the area origin); start_menu failed the same way on main's build at that time and passes with `--record` like yes_no_exit, with other workers' GemRB runs going (harness-env-gui-failures).
- Follow-ups: [harness-start-pos-null-probe](/tasks/harness-start-pos-null-probe.md), [ds1-party-teleport-ends-handler](/tasks/ds1-party-teleport-ends-handler.md) (the sewer handler TELEPORTs the party twice), [harness-env-gui-failures](/tasks/harness-env-gui-failures.md).
