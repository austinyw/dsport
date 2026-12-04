---
type: task
title: 'DS2 build: memorised spells for DS2 creatures'
description: 'ActorBuilder gives DS2 creatures no spells: creature_spells.CastRules reads DS1 DSUN.EXE spell sets. Find the DS2 EXE spell-set and slot tables and the DS2 SPIN ids, then memorise them like DS1.'
status: draft
task_state: done
priority: 4
size: M
depends_on: []
touches: [tools/creature_spells.py, tools/actors.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: memorised spells for DS2 creatures

**Opened (agent, 2026-12-03):** follow-up of [ds2-build-actors](/tasks/ds2-build-actors.md).

**Needs the user (agent, 2026-12-03):** DS2's spell-set table is not a data table in DS2's DSUN.EXE or RESOURCE.GFF in any shape that DS1 uses (see "Searched" below). The next step is reading the DS2 code that consumes charrec +56, which needs a 16-bit x86 disassembler. None is installed: there is no `ndisasm` (nasm) on PATH, so `ref/opends/tools/ovr-map/ovr-map.py --disasm` fails, and capstone is not in the venv. A `pip install --target build/scratch/pylib capstone` was refused by the auto-mode permission classifier.
**Question:** may a session install a disassembler, and which one? (a) `nasm` (e.g. `scoop install nasm`), so `ovr-map.py --disasm SEG` works as opends documents; (b) `capstone` into `.venv` (`.venv/Scripts/python.exe -m pip install capstone`); or (c) allow either through a permission rule. When you have answered, set this task `done`: the work continues in [ds2-spell-set-table](/tasks/ds2-spell-set-table.md), then [ds2-spell-spl](/tasks/ds2-spell-spl.md).

## Found (2026-12-03)
- charrec +56 = spell_group and +64 = psi_group hold up: DS1's are +62/+70 (yuan-ti `ds1_parsers.py` 0x3E/0x46) and DS2's charrec is DS1's minus 6 bytes (object-formats 2.4). Values in monsters.json: Draxan 7 or 8 (class 19, templar), Kranix/Jumah 7/8, Lord Warrior 1 (+ psi 8), El 2, Defiler/Fermin 3 (class 18), Nnamdi 4, Matthias 2 (class 11), Aravinda 6; psionic only: Mind Flayers 3, Intellect Devourers 2, Garzak 4, Jestris 6.
- **DS2 class -> slot-row table found:** DS2 DGROUP is file 0x4D000 (opends: `aFirstWizSpellAtLevel` DGROUP 0x656 = file 0x4D656, `aFirstClSpellAtLevel` 0x661). The class-code bytes sit at DGROUP 0x670 (file 0x4D670, 20 bytes) and the slot rows at DGROUP 0x684 (file 0x4D684, 16 words), the same layout as DS1's DS:0664/DS:0678. Class bytes equal DS1's except class 19 = 0x43 (priest rows 3+4; DS1 has 1). Slot rows 1-4, the only ones any class byte names, are identical to DS1's; rows 5+ differ (in DS1 they overlap a string and are never used). So `CastRules.slots` works for DS2 once it reads these two offsets.
- DS2 spell ids are not DS1's: DS2 SPIN id = DATA record + 1, 1..114 wizard, 115..234 cleric, 235..268 psionics (Fireball 28 in both, but Ice Storm DS1 46 / DS2 44, Hold Person DS1 87 / DS2 137, Cause Fear 79 / 125). `tools/spells.py` writes DS1 ids only (18 spells, `DSSP<DS1 id>`), so DS2 needs its own SPL set: [ds2-spell-spl](/tasks/ds2-spell-spl.md).

## Searched, not found (2026-12-03; scratch scripts were in the worktree's build/scratch)
- DS1's layout (10 sets x 7 int16 = SPIN id - 1, -1 empty, set 0 all -1) anywhere in DS2's DSUN.EXE, with widths 5..16 words: none.
- int16 rows, empty -1 or 0, ids raw or -1, widths 4..16, needing both wizard and priest rows: only pointer-like arithmetic runs at file 0x4E1F4 (no spell sets).
- byte rows (id - 1 fits a byte for wizard and cleric spells), widths 5..12: only code.
- The DS2 ids of DS1's templar sets (Cause Fear 125, Hold Person 137, Cause Blindness 148) and wizard set (9, 28, 19), as bytes or words, ids or id - 1, in DSUN.EXE and RESOURCE.GFF: only audio-sample noise.
- DS1's neighbour table before 3FB9:0110 (8-byte records `.. 25 ea 12 63 40 ff ff`): not in DS2.
- RESOURCE.GFF `DATA` 1001 (576 bytes, opends "sparse flag bytes"): read as 32-/36-byte spell bitmasks its rows give unrelated spell mixes and look like flag bytes, not sets.
- So DS2 likely builds a creature's spells in code (the AI's all-320 spell loop is ovr4 local 0x3540..0x3687, opends spell-effects.md 7) or keeps the sets in an overlay in another encoding. Next: disassemble the DS2 consumer of combat/charrec spell_group (and the ovr4 loop) with `ovr-map.py --disasm` and the `syms/ds2.toml` catalogue.

## Found
- `actors.ActorBuilder` sets `self.casts = None` when `game.ds2`, so DS2 CREs carry no spells. `creature_spells.CastRules` reads DS1's DSUN.EXE spell sets (3FB9:0110) and slot rows, and its spells are DS1 SPIN ids (`DSSP<id>.SPL`).
- `extract/ds2/records/monsters.json` (`ds1_parsers.parse_ds2_monsters`) carries `spell_set` = charrec +56 and `psionic_set` = +64. ref/opends `object-formats.md` 2.4 marks the +56..65 tail "H positional": check the offsets first (Draxan, a templar, has set 7; VA Member, a preserver, 4).
- Spells for DS2 itself (DS2 SPIN ids 1..269 -> SPL) may not exist yet: check before starting.

## User answer (2026-12-03)
Yes: a session may install a 16-bit x86 disassembler (nasm's `ndisasm` for `ovr-map.py --disasm`, or capstone into `.venv`). Install it as a normal step; record what was installed and how in [GemRB reference](/reference/gemrb-reference.md) or the data-formats reference so later sessions find it. Note: an unattended worker's `pip install` was refused by the auto-mode classifier before; if that happens again, say so in the task (this answer is the user's permission).

## Do
- Find the DS2 EXE's spell-set table and slot rows (same role as DS1's), make `CastRules` take either game, and turn `ActorBuilder.casts` back on for DS2.

## Done when
DS2 casters (Draxan, VA Members) have their spells memorised in their CREs; DS1 CREs are unchanged.

## Result (2026-12-03)
Installed `nasm` 3.02 (`ndisasm`) via `scoop install nasm`, verified `ref/opends/tools/ovr-map/ovr-map.py --disasm` on DS2's `DSUN.EXE`, and documented it in [Dark Sun data formats](/reference/dark-sun-data-formats.md). Unblocked [ds2-spell-set-table](/tasks/ds2-spell-set-table.md) and [ds2-spell-spl](/tasks/ds2-spell-spl.md) to carry the implementation.
