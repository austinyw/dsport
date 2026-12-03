---
type: task
title: 'Upstream PR: NextTriggerObject ID lookup (second gemtrig.ids ID, 0 default)'
description: 'GemRB recognises only the first NextTriggerObject ID in the trigger table (gemtrig.ids lists 0x40e0 and 0x4100), and NextTriggerObjectID defaults to 0, so in a game without it every trigger with ID 0 / 0x4000 is swallowed as NextTriggerObject.'
status: draft
task_state: open
priority: 2
size: S
depends_on: [/tasks/upstream-next-trigger-object.md]
touches: [gemrb-wt/pr-next-trigger-object-ids]
tags: [gemrb, upstream, scripts, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Upstream PR: NextTriggerObject ID lookup

## Goal
Every trigger ID that maps to `NextTriggerObject(O:Object*)` gets the NextTriggerObject handling in `ReadCondition`, and a game whose trigger table lacks it treats no trigger as NextTriggerObject.

## Context
Found by `/code-review medium` on [upstream-next-trigger-object](/tasks/upstream-next-trigger-object.md) (2026-12-03), both pre-existing on upstream master:
- `gemrb/unhardcoded/shared/gemtrig.ids` has `0x40e0 NextTriggerObject` and `0x4100 NextTriggerObject`; `GameScript.cpp` (around line 1604) stores only the first match in the global `NextTriggerObjectID`. A BCS compiled with the other ID keeps it as a normal trigger with no function, which `Trigger::Evaluate` swaps to False, so the block never fires. Check which ID each game's own trigger.ids uses (BG2/ToB, EE, IWD) before deciding whether this matters in practice.
- `NextTriggerObjectID = 0` (line ~1592) is the "not present" value, but `ReadCondition` compares it with `triggerID` (masked `& 0x3fff`), so trigger 0x0000/0x4000 would be taken as NextTriggerObject. Use a sentinel such as -1.
- Same upstream workflow as the parent: own `pr-<slug>` worktree on `upstream/master`, test on the demo, `/code-review medium`, `upstream_check.py lint`, issue + PR texts in `D:\Downloads\gemrb\pr-text\`, plus a `-submit` task. It may be better folded into the parent PR as a second commit if the parent is not yet pushed; decide when picking it up.
