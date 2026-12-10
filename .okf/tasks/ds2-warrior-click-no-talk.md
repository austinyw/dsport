---
type: task
title: 'DS2: clicking the Warrior DS123 in D2RG32 opens no dialog'
description: 'A click on D2RG32''s Warrior (DS123, ARE dialog G1550001, which has a page for DS123) walked the party up to him but opened no dialog within 10 s. Find out whether the click, the dialog''s root triggers or the actor setup is at fault.'
status: draft
task_state: done
parent: harness-aim-view-path-test
priority: 5
size: S
depends_on: []
touches: [tests/scenarios]
verify: [ds2_click_warrior_talk]
tags: [ds2, dialog]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T11:45:00Z
---

# DS2 Warrior DS123: click opens no dialog

**Opened (agent, 2026-12-10):** from [harness-aim-view-path-test](/tasks/harness-aim-view-path-test.md).

## Why
Talking to a guard by clicking him is ordinary play. If any DS2 creature with an ARE dialog fails to answer a click, players lose those lines (here only "Go away. I can't talk while I'm on duty.", but the cause may affect others). No DS2 scenario clicks a creature yet.

## Context
- D2RG32 actor "Warrior" at (495, 1752), CRE D1C00123 (script name DS123, EA 128), ARE dialog `G1550001`. The dialog's state s12 is `!Name("DS110"..."DS113",Myself) Name("DS123",Myself)`: "Go away. I can't talk while I'm on duty."
- Scenario: start D2RG32 [216, 1368], `GN029` 7, `{"click": "DS123"}`, `{"dialog": "G1550001"}` -> "dialog did not start" (the aim was `mouse`, dx -81). The `--video hidden` shot shows the party standing beside the Warrior. Run archived in that worktree as `20261210-113338-harness_aim_view`.
- Ideas: is the actor's scripting name `DS123` (the first instance's ARE name is "Warrior")? Does `Name("DS123",Myself)` hold? Was the click a ground click rather than on his feet circle? Try a `talk` step for comparison.

## Done when
Either the click opens G1550001 in a DS2 scenario (with the fix it needs), or the cause is documented as not a bug.

## Findings (2026-12-10)
- The dialog and actor are fine: a `talk` step opens G1550001 at s12 ("Go away. I can't talk while I'm on duty."), so `Name("DS123",Myself)` holds and the root has an unconditional fallback (s15) anyway. CRE D1C00123: EA 128, override script DS123 (only the attack/LOS/no-orders handlers; only TA123 is ever set), no IF_NOINT action.
- The click is aimed right: the far run (start 216,1368) and a near run (start 470,1660) logged the same `click` event (`pos [495,1752]`, `dx -81`, `aim mouse`, `raw [576,1752]`). The near run opened s12; the far run failed with "dialog did not start", and two `--video hidden` shots 2.5 s and 7.5 s after the click show the party still at the start (it never walked).
- Cause: the Warrior stands in the next corridor south. Search-map index 0 is NO_SEE (`terrain.2da` PASSABLE 4) and fills the rows between (cells 30,140-143), so the party cannot see him although the walk is only 39 cells (BFS over `D2RG32_sr.png`, indices 0/2 blocked). Stock GemRB `GameControl.cpp` 1328-1332 drops a hovered actor with EA >= CONTROLLED when `!area->IsVisible(gameMousePos)`, so the click is a ground click in the dark and does nothing. A player cannot click him from there either: not a port bug. The earlier note that the party stood beside him was a misread of the shot.
- Scenario `ds2_click_warrior_talk` (`covers_existing`): from the same start the party `move`s into his corridor (260,1752), then the click (235 px away, so the PC walks) opens G1550001 at s12 (`DTG1550001` = 12001). `--prove`: OK (main SKIP, this build PASS). Pitfall added to `.okf/project/pitfalls.md`.

**Result (2026-12-10):** done. Not a bug: the Warrior was out of the party's sight (a wall-separated corridor), and GemRB ignores clicks on unseen creatures; a click after walking into his corridor opens G1550001 s12.
