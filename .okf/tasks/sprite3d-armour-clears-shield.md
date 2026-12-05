---
type: task
title: 'Equipping armour without an animation code hides the shield overlay'
description: 'Inventory::EquipItem treats armour whose ITM animation code is not an armour level as a shield and blanks ShieldRef; check it in game and give DS armour a code that keeps the shield.'
status: draft
task_state: needs-user
priority: 7
size: S
depends_on: [/tasks/sprite3d-equipment-overlays.md]
touches: [tools/items.py]
tags: [sprites, items, equipment, claude-only]
verify_none: the proving scenario pilot/sprite3d_armour_shield needs locally rendered sprite3d BAMs, so it is not in --all and has no receipt; it was run by hand (see Result), and --all guards the rest
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T19:00:00Z
---

# Equipping armour without an animation code hides the shield overlay

Found in [equipment overlays](/tasks/sprite3d-equipment-overlays.md) (reading the shipped `Inventory.cpp`, not seen in game yet).

## Goal
A rendered PC (TYPE 6) keeps its shield overlay when it puts on or changes armour.

## Facts
- `Inventory::EquipItem`, `SLOT_EFFECT_ITEM` (armour slot): `armorLevel = AnimationType[0] - '1'`; if that is not 0-3 it calls `UpdateShieldAnimation(armour item)`, which sets `ShieldRef` to the armour's (empty) code, so the shield overlay vanishes until the shield is re-equipped. DS armour has no code (`items.py` `ANIM_CODE` leaves armour out on purpose: the first character picks the body's armour level, i.e. avatars.2da `AT_1`..`AT_4`).
- On a game load the slots equip in order (armour slot before the shield slot), so it shows only when armour changes during play.

## Steps
1. Scenario: rendered PC with a shield (as `tests/scenarios/pilot/sprite3d_gear.json`), then equip armour; shot.
2. If the shield vanishes: give DS armour the code `1A` (armour level 0, which every DS avatars.2da row maps to the same prefix; check `check_anims` and the TYPE 21 rows' `AT_*` columns first) or `2A`-`4A` by weight once rendered armour levels exist.

## Done when
The shield stays drawn after an armour change (shot), and `harness.py --all` passes.

## Result
2026-12-05: every SLOT_EFFECT_ITEM item (not only armour: rings, amulet, belt, boots, cloak, bracers, legs) takes the armour-level path, so `tools/items.py` gives all worn types `WORN_CODE = '1A'` (level 0; DS avatars.2da rows map it to the same prefix, so bodies don't change; `ANIM_CODE` and gear colours unchanged). Scenario `tests/scenarios/pilot/sprite3d_armour_shield.json` (needs the rendered BAMs, not in `--all`; rendered `--body mpfb --gear axe,shield`): the shield overlay is drawn in `armour_shield_before`, `_armour` (chain DI01036) and `_ring` (DI01508; `_armour` and `_ring` are pixel-identical), and gone only in the control shot `_none` (shield removed).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: sprite3d-armour-clears-shield: ds1: flaky (passed only on rerun): door_stuck sprite3d-armour-clears-shield: ds2: accepted failures (they fail in main's baseline too): ds2_allegiance, ds2_death_give, ds2_journal_end sprite3d-armour-clears-shield: merge refused (nothing merged), the suite gate (finish-suite-gate): verify: sprite3d_armour_shield is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

- check-done-when: pass - On a fresh `build_game.py ab` of this branch, `harness.py sprite3d_armour_shield.json` passed 4/4 with the shield drawn in the before, armour and ring shots and gone only in the `_none` control, and `harness.py --all -j 4` ended `135/135 passed in 2773s (-j4), reruns 16s`, exit 0 (door_stuck passed on rerun).
- check-scenarios: pass - The new scenario equips the shipped armour and ring items through `CreateItem` into their slots, so the engine's real `Inventory::EquipItem` path runs (the same way as `items_inventory`), and it checks the built items' `AnimationType == '1A'`, which the scenario does not set itself.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/pilot/sprite3d_armour_shield.json`; no existing expect, wait or timeout changed.
- check-todo-delta: n/a - This is an item-data change in `tools/items.py`, not a translator or script-patch task.
- check-followups: pass - The only filed task, `upstream-equip-item-clears-shield.md`, is new upstream scope (check BG data, then open an issue and PR), not part of this task's "Done when".

### Verifier fail 2 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: sprite3d-armour-clears-shield: ds2: accepted failures (they fail in main's baseline too): ds2_journal_end sprite3d-armour-clears-shield: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: failing and not failing in main's baseline: ds2_allegiance, ds2_death_give (fix them, then run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again)

- check-done-when: pass - On my fresh `build_game.py ab` build, `harness.py sprite3d_armour_shield.json` passed 4/4 and the cropped shots show the shield in before, armour and ring and gone only in `_none`; `harness.py --all -j 4` ended `135/135 passed in 2295s (-j4)`, exit 0.
- check-scenarios: pass - The new scenario puts the shipped chain armour (DI01036) and a ring (DI01508) into their slots with `GemRB.CreateItem`, so the engine's real `Inventory::EquipItem` path runs as in the existing `items_inventory` and `sprite3d_gear` scenarios, and its check that the built items have `AnimationType == '1A'` reads the build output, not anything the scenario set.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds `tests/scenarios/pilot/sprite3d_armour_shield.json`; no existing expect, wait or timeout changed.
- check-todo-delta: n/a - This changes item data in `tools/items.py`; it is not a translator or script-patch task.
- check-followups: pass - The only filed task, `upstream-equip-item-clears-shield.md`, is new upstream scope (check BG data, then open an issue and PR) and is not part of this task's "Done when".

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?
