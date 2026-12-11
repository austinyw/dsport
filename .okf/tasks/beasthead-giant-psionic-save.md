---
type: task
title: 'Beasthead Giant: the 2e save vs spells that negates psionic attacks'
description: 'MC p46 gives the Athasian giants (desert, plains, beasthead) a save vs spells that totally negates any psionic attack; GemRB has no per-attack save protection, so pick an approximation (or none) for DS2''s Beasthead Giant.'
status: draft
task_state: proposed
parent: monster-psionic-immunity-books
priority: 6
size: S
touches: [tools/actors.py, tools/spells.py, tests/scenarios]
tags: [rules, creatures, psionics, 2e]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Beasthead Giant: psionic save from the 2e book

**Opened (agent, 2026-12-11):** from [monster-psionic-immunity-books](/tasks/monster-psionic-immunity-books.md).

## Why
The user chose the book for the giants' psionic defense. The Dark Sun Monstrous Compendium p46 (pdftotext of
`2e pdfs/Dark Sun - Monstrous Compendium.pdf`) says: "Desert giants are naturally resistant to all types of psionics.
When attacked psionically, a desert giant may save versus spells to totally negate the effect." Plains giants have
the same resistance; beasthead giants "possess the same resistance to psionic powers that desert giants do" (their
stat block says SPECIAL DEFENSES Nil). So it is a save that negates, not immunity. The only giant in DS1/DS2 data is
DS2's Beasthead Giant (`actors.BACKSTAB_IMMUNE_DS2_NAMES`).

GemRB has no protection with a per-attack chance: 0xCD Protection:SecondaryType is all or nothing
(`EffectQueue.cpp` "Resisted by usage/secondary type"), the decrementing variant counts uses, and an effect's
probability on the giant's own CRE is rolled once when it is applied, not per incoming spell.

## Options (user picks)
1. Full immunity (0xCD, as the rampager's 50 % in DS1 became immunity): overstates it.
2. Nothing (DS2.EXE's behaviour): understates it.
3. A save on the psionic SPLs' own effects: changes every other target too, so it would need per-target gating
   (no plain GemRB mechanism found).

## Done when
The user's choice is built for the Beasthead Giant, with a scenario.
