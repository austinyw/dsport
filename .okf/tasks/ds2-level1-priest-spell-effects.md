---
type: task
title: 'DS2: give Invisibility to Undead, Protection from Evil and Shillelagh their effects'
description: 'DS2 121, 123, 127 are still castable stubs (spells.NONE); DS1 now has them, but DS2 needs its own conditions (54, 75) traced in DS2.EXE and its own club (DS2 RDFF 30024 is an arrow).'
status: draft
task_state: done
parent: ds1-level1-priest-spell-effects
priority: 6
size: M
depends_on: [/tasks/ds1-level1-priest-spell-effects.md]
touches: [tools/spells.py, tests/scenarios/ds2_level1_priest_effects.json]
tags: [ds2, spells, fidelity]
verify: [ds2_level1_priest_effects]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: three level-1 priest spells with no effect

**Opened (agent, 2026-12-12):** follow-up of [ds1-level1-priest-spell-effects](/tasks/ds1-level1-priest-spell-effects.md). DS1's Invisibility to Undead 75 (opcode 100 Protection:Creature GENERAL UNDEAD), Protection from Evil 77 (opcode 219 against LE/NE/CE) and Shillelagh 80 (opcode 111, club DI30024) now have DS1's effects, so the `spells.py --selftest` namesake check no longer pairs DS2 117/121/123/127 with DS1 71/75/77/80.
- DS2 121 Invisibility to Undead (DS2 condition 54) and 123 Protection from Evil (75): check what DS2.EXE's combat rules give them (DS2's condition names at `0x41B0B + 31 * (code - 5)`); if they match DS1's, reuse `spells.invisible_to_undead` / `protection_from_evil` and restore the pairs.
- DS2 127 Shillelagh: DS2's RDFF 30024 is "Arrow of harm"; find DS2's conjured club record (if any) before reusing opcode 111.
- DS2 117 Curse stays DS2 Cursed 22 (to hit and saves), unlike DS1's to-hit-only Cursed 12.

**Why:** the DS2 default party's priest books carry these spells as no-ops.

## Done when
Each of the three has its DS2 effect (or a documented reason it cannot), checked in a DS2 scenario.

## Result
Done 2026-12-14. Verified DS2 condition names (`0x41B0B + 31*(code-5)`): cond 54 = `'Invisible to Undead'`, cond 75 = `'Protected vs Evil'`, with DS2 catalogue entries matching DS1 75/77/80; found DS2's conjured club at `RDFF 6975` (`DI06975`, `+1 Shillelagh`, `bt=90`, 2d4 mace, already built in override). Updated `tools/spells.py`: DS2 121 -> `invisible_to_undead` (opcode 100 GENERAL UNDEAD, 6 rounds), DS2 123 -> `protection_from_evil` (opcode 219 vs LE/NE/CE, 3*L rounds), DS2 127 -> `shillelagh(L, DS2_SHILLELAGH_ITM)` (opcode 111 `DI06975`, 4+L rounds); restored `(121, 75)` and `(123, 77)` in `selftest_ds2` and added DS2 Shillelagh 127 check (`selftest: ok (52 DS1, 99 DS2 spells)`). DS2 117 Curse stays DS2 Cursed 22. Added `tests/scenarios/ds2_level1_priest_effects.json`; `harness.py --prove ds2_level1_priest_effects`: main's game FAIL 6/7, this build PASS 7/7.
