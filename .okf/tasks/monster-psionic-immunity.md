---
type: task
title: 'Monster psionic immunity: DS1 types 2/10/12/15/23 and DS2 codes 2/3/11/17 resist the port''s psionic SPLs'
description: 'Give the monsters that DSUN.EXE / DS2.EXE mark psionic-immune (element bit 0x400) a GemRB protection against the port''s psionic SPLs: 0xCD Protection:SecondaryType once those SPLs share a secondary type, else 0xCE per SPL.'
status: draft
task_state: done
verify: [ds2_magma_golem_psionic_immunity, creature_psionic_psurlon, psionics_telepathy]
parent: monster-defenses-ds2
priority: 4
size: S
touches: [tools/actors.py, tools/creature_spells.py, tests/scenarios]
tags: [rules, creatures, psionics, 2e, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T22:10:00Z
---

# Monster psionic immunity

**Opened (agent, 2026-12-10):** from [monster-defenses-ds2](/tasks/monster-defenses-ds2.md).

## Why
Both games make some monsters immune to psionics (DS1 resistance rows of types 2, 10, 12 rampager 50 %, 15, 23
psurlons; DS2 immunity words of codes 2 Giant Skeleton, 3 Magma Golem, 11 Obsidian Golem / Int. Devourer, 17), and
the tarrasque and desert giants are psionic-immune in the books. `ds1_defenses` / `ds2_defenses` skip it: GemRB has
no psionic element, and the port fakes psionics with SPLs ([Psionics](/gameplay/psionics.md)).
"Defenses with no GemRB mechanism" in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md).

## Do
1. Check whether the port's psionic SPLs share a secondary type (or can be given one cheaply).
2. Add 0xCD Protection:SecondaryType (or 0xCE per psionic SPL) to the CREs of the codes/types above.
3. Scenario: a psionic power cast at a Magma Golem (DS2) has no effect.

## Done when
The psionic-immune monsters of both tables ignore the port's psionic SPLs and the scenario passes.

## Result
**Result (agent, 2026-12-11):** every psionic power SPL (`spells.spl` game `psi`) has secondary type 14 (`spells.PSI_SECTYPE`, SPL header 0x27), and `actors.ds1_defenses` / `ds2_defenses` give DS1 types 2, 10, 12, 15, 23 and DS2 codes 2, 3, 11, 17 opcode 0xCD Protection:SecondaryType P2 14 (`PSI_IMMUNE_DS1_TYPES` / `PSI_IMMUNE_DS2_CODES`). GemRB checks it per effect of a spell cast by someone else (EffectQueue.cpp `fx.SecondaryType && !self`), so monsters' own powers on themselves still work. The rampager's DS1 50 % became full immunity (all-or-nothing protection; the 2e book says immune). Scenario `ds2_magma_golem_psionic_immunity` (Ego Whip at a Magma Golem: asleep on main's game, awake here; `--prove` OK). Book-only immunities (tarrasque, desert giants): proposed [monster-psionic-immunity-books](/tasks/monster-psionic-immunity-books.md).
