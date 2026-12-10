---
type: task
title: 'DS2: give Aravinda priest spell slots (her record has no classes)'
description: 'Aravinda (D1C00002) is the only set-6 creature, the only one with cures and Heal, but her DS2 record lists no classes, so the slot rule (DS2.EXE and creature_spells.CastRules) memorises none of her 13 set spells. The ally-heal AI (ds2-ai-heal-apply) therefore never fires in play. User (2026-12-08): give her made-up priest slots so she casts her set.'
status: draft
task_state: done
verify: [ds2_ai_heal_ally]
priority: 4
size: S
parent: ds2-ai-heal-apply
depends_on: []
touches: [tools/creature_spells.py, tools/actors.py, tests/scenarios]
tags: [ds2, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T04:30:00Z
---

# DS2: Aravinda has no spell slots

**Found (agent, 2026-12-08, in [ds2-ai-heal-apply](/tasks/ds2-ai-heal-apply.md)).**

## What
- `extract/ds2/records/monsters.json`: Aravinda, `spell_set` 6, `classes` [], wis 10, hp 105. Every other DS2 caster has at least one class (e.g. Templar [[19, 10]]).
- `CastRules.slots` deals slots from the classes (as DS2's ovr8 does, [creature spell sets](/gameplay/creature-spell-sets.md)). With none she gets 0, so her CRE (`D1C00002`) knows all 13 set-6 spells but has **no memorised spell**. Checked in the built CRE: 13 known, 0 memorised, level 1.
- So she casts nothing in DS2, and by the same rule nothing in the port. Set 6 is the only set with Cure Serious Wounds 171, Cure Critical Wounds 195 and Heal 211. That means the ally-heal AI built in ds2-ai-heal-apply (the user's choice (b)) has no caster in play. Its scenario `ds2_ai_heal_ally` gives her slots by script to test the rule.

## Decision for the user
1. **Give her made-up slots** (e.g. as a level 10-12 priest; DS2 does not say her level), so she casts her set, heals included, when she fights beside the party. This is a port decision against DS2's data.
2. **Leave her a non-caster**, as DS2 plays (the exe deals her nothing). The heal AI then stays for a future caster with cures.

## Decision (user, 2026-12-08)
Option 1: Aravinda gets spell slots. Pick a priest level that can cast her whole set (Heal 211 is a 6th-level priest spell, so at least level 11 by the 2e table), give the level and its source/reason in the concept, and record it as a port decision against DS2's data.

## Done when
The choice is applied: for 1, `actors.py`/`CastRules` gives her slots and `ds2_ai_heal_ally` drops its scripted slots. For 2, the concept notes it and this task closes.

## Result (agent, 2026-12-10)
- Applied option 1: `creature_spells.DS2_PORT_CLASSES = {2: [[1, 17]]}` (Air Cleric 17), applied to the DS2 record by `actors.ActorBuilder` (DS1 unaffected). Why 17 and the port decision are in [creature spell sets](/gameplay/creature-spell-sets.md) (DS2 cast counting).
- `creature_spells.py --selftest` ok: level 17 deals every set-6 position, level 16 misses one. Its set-9 check now expects Armor known once with no cast (Armor has a DSSP SPL).
- Built DS2 (`build_ds2.py ab`): in game Aravinda (D1C00002) has memorised DSSP171 x2, DSSP195 x4, DSSP211 x2 with no scripted slots. `ds2_ai_heal_ally` PASS 3/3 (31 s) and she heals Player1.

## Finish

### Finish refusal 1 (2026-12-10)

Reason:  ds1 REFUSED verify-missing ds2-aravinda-spell-slots ds2-aravinda-spell-slots: merge refused (nothing merged), the suite gate (finish-suite-gate): ds1: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\ds2-aravinda-spell-slots\build\receipt-ds1.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate ds2-aravinda-spell-slots` in the worktree (after its build), commit, then finish again task ds2-aravinda-spell-slots has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

Resolved (2026-12-10): the branch changes tools/, so finish wants a DS1 receipt too; the worker-gate-every-game retry built DS1 here and its gate passed 15/15 (`build/receipt-ds1.json`). Added `verify: [ds2_ai_heal_ally]` (PASS in receipt-ds2). The verifier had passed the work; state back to done.
