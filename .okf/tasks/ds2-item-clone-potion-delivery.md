---
type: task
title: 'DS2: Xarax hands over creatures instead of the ordered potions (CLONE of an item, GPL 229)'
description: 'GPL 229 delivers a finished order by CLONEing the potion item at the speaker and GIVEing it; the port writes CreateCreatureObjectOffset("D1C31930",..), so a paid order puts no potion in the inventory.'
status: draft
task_state: done
priority: 4
size: S
parent: gap-cond-money-batch-multiply
depends_on: []
touches: [tools/translate/actions.py, tools/translate/core.py, tools/translate/driver.py, tools/actors.py, tools/build_game.py, tests/scenarios]
verify: [ds2_potion_delivery, item_ground_drop, ds2_money_batch]
tags: [translation, ds2, todo-gap]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T01:00:00Z
---

# DS2: Xarax's potions are delivered as creatures

**Opened (agent, 2026-12-17):** found by [gap-cond-money-batch-multiply](/tasks/gap-cond-money-batch-multiply.md), which made the batch purchase and its order record work.

**Result (agent, 2026-12-17):** done. The premise was half right. GPL 229@0x15ae gives the potions with `lnum[5] = GIVE(5, potion, gname[5], 9999)`; the CLONE only drops what did not fit. `actions.set_call` now maps `SET v = GIVE(..)` (gives, v = count), so the CLONE branch folds away: G2290001 state 2 runs `GiveItemCreate("DI31930",LastTalkedToBy,0,0,0)` x5. The same mapping clears DS1 GPL 115@0x0bfe: DS1 TODO lines 18,056 -> 18,020, DS2 unchanged. Every other CLONE/TRANSFORM of a carryable item (DS1 105, DS2 121 sites outside a GIVE == 0 fallback, decoded from GPLDATA) no longer makes a creature that looks like the item. At the player's own cell it is `GiveItemCreate`; elsewhere the helper `D1I<oid>` drops the real ITM in a ground pile and goes. It stays as an invisible place mark when a script names `DS<oid>`. Built: DS1 51 helpers (8 marks), DS2 45 (12 marks); `D1C` of an item left in the built dialogs/scripts: 0 in both (was 49 DS1, 43 DS2 objects). Scenarios: `ds2_potion_delivery` (5 potions in the pack, none on a second talk, no DS31930 creature), `item_ground_drop` (D1RG09 init drops the grapes, the party takes them from the pile; the bag-of-sand mark stays), `ds2_money_batch` still passes. Follow-ups: [item-mark-take-ground-item](/tasks/item-mark-take-ground-item.md), [clone-item-pickup-trigger](/tasks/clone-item-pickup-trigger.md). Doc: "New items from scripts" in [Translator internals](/translation/translator-internals.md).

## Context
- `work/ds2/merged/dlg/G2290001.d` state 2 ("I finished the potions of healing. Here they are.") runs `CreateCreatureObjectOffset("D1C31930",LastTalkedToBy,[0.0])` five times. 31930 is the potion: the build has `DI31930.ITM`, and also a `D1C31930.CRE` made because the script "creates" it. 31942 also has both files.
- The GIVE that should pick the potions up is a TODO: `GPL 229@0x15ae SET(lnum[5], GIVE(lnum[4], NUMTONAME(lnum[2]), gname[5], 9999))  -- assignment not expressible`.
- Read from the built dialog and override folder, not yet seen in play.
- `actions.CLONE` only creates creatures ([ds2-death-handler-clone-loot](/tasks/ds2-death-handler-clone-loot.md)); object 5158 there is a corpse container, not an item to carry.
- Xarax himself has no dialog in play until [gap-talk-trigger-unplaced](/tasks/gap-talk-trigger-unplaced.md) is done; scenario `ds2_money_batch` sets it by hand.

## Approach
1. When the cloned object is a carryable item, give it to the speaker (`GiveItemCreate` with the count) instead of creating a creature, and treat the GIVE after it as done.
2. List the other CLONEs of carryable items in both games first, so the rule is checked on each.

## Justification
A batch costs up to 180,000 and the player gets nothing for it.

## Done when
A DS2 scenario collects a finished order (GN112 = 1, GN113 = 0, GF506 = 1) and finds the potions in the inventory, and no `CreateCreature` of a carryable item is left in the built dialogs.

## Finish

### Finish refusal 1 (2026-12-17)

Reason: REFUSED conflict tools/build_game.py ds2-item-clone-potion-delivery: merge conflict in tools/build_game.py: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging tools/actors.py Auto-merging tools/build_game.py CONFLICT (content): Merge conflict in tools/build_game.py Automatic merge failed; fix conflicts and then commit the result.
Resolved (agent, 2026-12-17): merged main; kept both sides in build_game.py (DS2 Dust devil build + item-drop helpers). After full DS1/DS2 rebuilds, ds2_potion_delivery, ds2_money_batch and item_ground_drop all pass.
