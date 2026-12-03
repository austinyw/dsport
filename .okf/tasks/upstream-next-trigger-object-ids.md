---
type: task
title: 'Upstream PR: NextTriggerObject ID lookup (second gemtrig.ids ID, 0 default)'
description: 'GemRB recognises only the first NextTriggerObject ID in the trigger table (gemtrig.ids lists 0x40e0 and 0x4100), and NextTriggerObjectID defaults to 0, so in a game without it every trigger with ID 0 / 0x4000 is swallowed as NextTriggerObject.'
status: draft
task_state: in-progress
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

## Work session (2026-12-03)
- **Decision: folded into the parent PR** as a second commit, since `pr-next-trigger-object` is not pushed yet and both changes touch the same `ReadCondition` line (two PRs would conflict). No own `pr-<slug>` worktree; [upstream-next-trigger-object-submit](/tasks/upstream-next-trigger-object-submit.md) now depends on this task and pushes both commits.
- **Which ID matters:** the EEs' trigger.ids use 0x40E0 for NextTriggerObject; TobEx (BG2) uses 0x4100 (its MovementRate etc. follow at 0x4101+, as in `gemtrig.ids`). So BG2+TobEx scripts were the ones hit. IWD2's own `gemtrig.ids` lists only 0x4100.
- **Fix** (`pr-next-trigger-object` commit `662f59446`, signed `G`, +3/-8): new trigger flag `TF_NEXT_OBJECT` (32) on the `nexttriggerobject` TriggerLink, so `SetupTriggers`/`SetupOverrideTriggers` put it in `triggerflags[]` for every ID it is loaded under (trigger.ids or gemtrig.ids); `ReadCondition` tests the flag; the `NextTriggerObjectID` global (and its 0 default) is gone. The name is short so the `TF_` define block keeps its alignment.
- **Test** (`tools/gemrb_next_trigger_object_test.py` now takes an optional trigger ID, default 16608 = 0x40e0): before (parent-only build, `build/ntotest/before-4100`, ID 0x4100) `Unhandled trigger code: 0x100 nexttriggerobject`, Range runs with Sender AR0100 and the block never fires. After (`ids-4100`, `ids-40e0`): both IDs run Range with Sender PROTAGON and fire DayNight once; control Range from AR0100 never fires; NoSuchObj block never fires. The 0-default case was not run (the demo always loads gemtrig.ids); by code, no trigger has the flag unless the nexttriggerobject link is mapped to its ID.
- clang-format 17 on the changed lines: 0 replacements. `upstream_check.py lint`: one finding (`NULL` in the added TriggerLink line) fixed to `nullptr` and amended (not rebuilt for that token change); now 0, exit 0.
