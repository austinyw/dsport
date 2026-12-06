---
type: task
title: 'Upstream: equipping a worn item with no animation code clears the shield overlay'
description: 'Inventory::EquipItem calls UpdateShieldAnimation for every SLOT_EFFECT_ITEM item whose code is not an armour level (rings, boots, belts too), blanking ShieldRef; check it in a BG game and open an issue/PR if it reproduces.'
status: draft
task_state: done
parent: sprite3d-armour-clears-shield
priority: 8
size: S
depends_on: []
touches: []
verify_none: 'upstream GemRB fix, no dsport game change; checked by tools/gemrb_ring_shield_bgee_test.py on stock BG:EE (master vs fixed build) and the GemRB unit tests'
tags: [upstream, items, equipment]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# Upstream: equipping a worn item with no animation code clears the shield overlay

Found in [armour clears shield](/tasks/sprite3d-armour-clears-shield.md). dsport works around it with ITM code `1A` on every worn type (`tools/items.py` `WORN_CODE`).

## Facts
- `gemrb/core/Inventory.cpp` (0.9.5 ship tree :1052-1064, master :1043-1055), `EquipItem`, `case SLOT_EFFECT_ITEM`: `armorLevel = AnimationType[0] - '1'`; outside 0-3 it calls `UpdateShieldAnimation(itm)`, which `SetUsedShield(itm->AnimationType)`: an empty code blanks `ShieldRef` and the offhand overlay.
- SLOT_EFFECT_ITEM (slottype.2da EFFECT 1) is not only the armour slot: gloves, rings, amulet, belt, boots, cloak use it too. So in any game, putting on a ring with an empty code during play would hide the shield until it is re-equipped (on load the shield slot equips after them, hiding it).
- Not checked in a BG game; BG rings may have a blank code (check an ITM 0x22). Maybe the call is meant for PST/IWD robes; read the git blame first.

## Steps
1. Check BG1/BG2 data: which worn non-armour ITMs have a blank or non-'1'..'4' code.
2. If it reproduces (shield vanishes after equipping a ring in the GemRB demo or BG), open an issue and a PR limiting the shield update to the armour slot or to items with a code, per the upstream PR workflow (two tasks: work + `-submit`).

## Done when
Either an upstream PR is ready for review, or the task notes why GemRB's behaviour is intended.

## Outcome (2026-12-06)
Reproduced on stock BG:EE and fixed; PR ready on `pr-equip-item-shield` (`D:\Downloads\gemrb\gemrb-wt\pr-equip-item-shield`), signed commit 31bd34e3e on `upstream/master` 7ebfa5f18. Push and open it: [upstream-equip-item-clears-shield-submit](/tasks/upstream-equip-item-clears-shield-submit.md).
- **Data** (KEY/BIFF scan, `TYPE 0x1C`, code `0x22`): every worn non-armour item has a blank code. BG:EE: ring 121 `'  '` + 2 NUL, amulet 50+1, belt 14+2, boots 12+2, bracers 18, cloak 25+2. BG2:EE: ring 168+26, amulet 80+12, belt 19+3, boots 20+2 (+ DASBOOT `r\0`), bracers 28+4, cloak 23+8 (+ CLCK28 `2W`, read as armour level 1). IWD: all blank.
- **History**: the `else UpdateShieldAnimation(itm)` branch dates from bbc23d81c (2006, "started implementing armour level"); 49ba95ea7 (2024, #2228) only added the changed-or-not return. Unequip (`RemoveSlotEffects`, SLOT_EFFECT_ITEM) never touches the shield.
- **Reproduced** with `tools/gemrb_ring_shield_bgee_test.py` (new; template `gemrb_gear_colour_bgee_test.py`): master build, new BG:EE game, KHALID given SW1H01 (slot 11) + SHLD05 (slot 23), shot1 shows the shield; RING01 into slot 5, shot2: shield gone and the one-weapon stance (`build/ringshield/before/`, crop `D:\Downloads\gemrb\pr-text\equip-item-shield-before.png`).
- **Fix**: `Inventory::EquipItem`, `case SLOT_EFFECT_ITEM`: `else if (itm->AnimationType[0] != ' ' && itm->AnimationType[0] != 0)` before `UpdateShieldAnimation` (same blank test as `UpdateShieldAnimation`). Items with a code (and armour) unchanged; return value stays `true` (only weapon slots use it).
- **After**: same script on the fixed build: shield drawn after RING01 (slot 5), BOOT01 (`... BOOT01 128`, slot 9) and CHAN01 (`... CHAN01 2`, slot 24) (`build/ringshield/after*`, crop `equip-item-shield-after.png`: shield / ring / boots / chain).
- **Checks**: clang-format 17 `<replacements>` empty on lines 1048-1050; `upstream_check.py lint` 0 findings; `gemrb_build.py --only test` with `-DUSE_TESTS=ON`: 283 passed, 0 known failures, 0 new.
- Texts: `D:\Downloads\gemrb\pr-text\issue-equip-item-shield.md`, `pr-equip-item-shield.md`. Only master was run; the 0.9.5 code is the same (gemrb-facts), box left unticked.
- Review (`/code-review medium`): no new bug; pre-existing gap for non-blank non-armour worn codes filed as [upstream-worn-item-code-shield](/tasks/upstream-worn-item-code-shield.md); nit (duplicate blank test, also in `UpdateShieldAnimation`) left: a two-term check, a helper would touch a second function.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: upstream-equip-item-clears-shield: merge refused (nothing merged), the suite gate (finish-suite-gate): task upstream-equip-item-clears-shield has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - I ran the repro on the master build (shield gone after RING01 into slot 5) and on the fixed build (shield kept), and the PR branch holds signed commit 31bd34e3e on upstream/master 7ebfa5f18 with the issue and PR texts in D:\Downloads\gemrb\pr-text, so the upstream PR is ready for review.
- check-scenarios: n/a - `git diff main...HEAD --stat -- tests/` is empty; the only new runnable file is the upstream repro tool tools/gemrb_ring_shield_bgee_test.py, not a dsport scenario.
- check-loosened: n/a - the branch makes no changes under tests/, so no expect, wait or timeout changed.
- check-todo-delta: n/a - this is an upstream GemRB engine fix, not a translator task.
- check-followups: pass - upstream-equip-item-clears-shield-submit is the needs-user push/open half of the two-task PR workflow, and upstream-worn-item-code-shield covers non-blank, non-armour codes such as DASBOOT, which this task's "Done when" does not include.

Fixed (2026-12-06): added a `verify_none:` line (upstream-only fix, no dsport scenario applies; the branch changes nothing under `tests/` or the game).

Re-claimed (2026-12-06): the branch was already merged into main (99c01e71), but the task file still said `task_state: open`, so `session.py start` handed it out again. No new work was needed, so the state is now `done`.
