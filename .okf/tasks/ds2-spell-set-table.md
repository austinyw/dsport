---
type: task
title: 'DS2 build: read the DS2 creature spell sets and memorise them'
description: 'Disassemble the DS2 DSUN.EXE code that turns charrec +56 (spell_group) into a creature''s spells, then make creature_spells.CastRules read DS2 (sets + the class/slot tables at DGROUP 0x670/0x684) and turn ActorBuilder.casts on for DS2.'
status: draft
task_state: done
priority: 4
size: M
depends_on: [/tasks/ds2-creature-spells.md]
touches: [tools/creature_spells.py, tools/actors.py, tools/build_game.py]
verify: [creature_spell_memorize]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: read the DS2 creature spell sets and memorise them

**Opened (agent, 2026-12-03):** the work of [ds2-creature-spells](/tasks/ds2-creature-spells.md), waiting there for a disassembler (needs-user). Read that task's "Found" and "Searched, not found" first: the data searches are done, don't repeat them.

## Goal
DS2 creatures with a spell_group (charrec +56) get their spells memorised in their CREs, the way DS1's do.

## Approach
- With the disassembler the user allowed, find where DS2 reads the combat/charrec spell_group (start from the AI spell loop, ovr4 local 0x3540..0x3687, and `ref/opends/tools/ovr-map/syms/ds2.toml`; `ovr-map.py --disasm SEG`). Pin the set data (table, encoding) or the code that builds the list.
- `creature_spells.CastRules(game)`: for DS2 read the class bytes at file 0x4D670 and slot rows at 0x4D684 (same layout as DS1, class 19 = 0x43), plus the DS2 sets; spell levels and kinds come from DS2 ids (1..114 wizard, 115..234 cleric; level bounds `aFirstWizSpellAtLevel` 0x4D656 / `aFirstClSpellAtLevel` 0x4D661).
- `actors.ActorBuilder`: drop the `None if game.ds2` and pass DS2's rules; resrefs come from [ds2-spell-spl](/tasks/ds2-spell-spl.md) (that task may need to land first, or skip ids without an SPL like DS1 does).
- Record the table in `.okf/gameplay/creature-spell-sets.md`.

## Done when
Draxan (set 7/8) and a VA Member have their spells memorised in their DS2 CREs (`creature_spells.dump`); `creature_spells.py --selftest` passes and DS1 CREs are byte-identical.

## Outcome (2026-12-04)
- `creature_spells.CastRules(game)` reads DS2's 13 sets (far-pointer table `429C:0014`), level bounds and class/slot tables; `actors.ActorBuilder` uses it for DS2. Table and addresses: `.okf/gameplay/creature-spell-sets.md` "DS2 creature spell sets".
- DS2 build: 34 CREs carry memorised spells; Draxan set 7 (37 casts) and VA Member set 4 (15 casts) checked with `creature_spells.dump`. `--selftest` passes; DS1 CREs byte-identical to main's (424 Stage A, 445 Stage B).
- `build_game.compile_game` no longer writes DS1's 18 `DSSP` SPLs into the DS2 build (DS2 ids differ, a DS2 caster would have cast the wrong spell). DS2's SPLs: [ds2-spell-spl](/tasks/ds2-spell-spl.md).
- Follow-ups: [ds2-dscombat](/tasks/ds2-dscombat.md) (DS2 weights/resrefs in the combat script), [ds2-spell-cast-cap](/tasks/ds2-spell-cast-cap.md) (the possible 2-cast cap in ovr8 0x0059, not ported).
