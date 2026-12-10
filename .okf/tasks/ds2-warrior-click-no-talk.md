---
type: task
title: 'DS2: clicking the Warrior DS123 in D2RG32 opens no dialog'
description: 'A click on D2RG32''s Warrior (DS123, ARE dialog G1550001, which has a page for DS123) walked the party up to him but opened no dialog within 10 s. Find out whether the click, the dialog''s root triggers or the actor setup is at fault.'
status: draft
task_state: proposed
parent: harness-aim-view-path-test
priority: 5
size: S
depends_on: []
touches: [tests/scenarios]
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
