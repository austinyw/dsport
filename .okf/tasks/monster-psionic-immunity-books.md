---
type: task
title: 'Psionic immunity from the 2e books: tarrasques (DS2 code 5) and desert giants'
description: 'Decide whether the tarrasques and desert giants, psionic-immune only in the 2e books (DS2.EXE does not mark them), get the 0xCD Protection:SecondaryType 14 that monster-psionic-immunity gives the DS-table monsters.'
status: draft
task_state: done
verify: [ds2_tarrasque_psionic_immunity]
parent: monster-psionic-immunity
priority: 5
size: S
touches: [tools/actors.py, tests/scenarios]
tags: [rules, creatures, psionics, 2e]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# Psionic immunity from the 2e books

**Opened (agent, 2026-12-11):** from [monster-psionic-immunity](/tasks/monster-psionic-immunity.md).

## Why
[monster-psionic-immunity](/tasks/monster-psionic-immunity.md) gave psionic immunity (0xCD Protection:SecondaryType
`spells.PSI_SECTYPE` 14) to the monsters DSUN.EXE / DS2.EXE mark psionic-immune. The 2e books also make the
tarrasque ("immune to ... all psionics", MM p1907; DS2 Tarrasque and Bit o'Tarrasque, defense code 5) and the desert
giants ("resistant to all psionics", MC p46) immune, but DS2.EXE's immunity word for code 5 has no psionic bit.
Following the books changes DS2's behaviour, so it needs the user's call
([ds-vs-gemrb](/decisions/ds-vs-gemrb.md)). "DS2 creatures" in
[Monster defenses](/reference/2e-dark-sun/monster-defenses.md).

## Do
1. User: book (immune) or DS2.EXE (not immune)?
2. If book: a name list (Tarrasque, Bit o'Tarrasque, the desert giants), not code 5 in `actors.PSI_IMMUNE_DS2_CODES`: code 5 is a shared fire-immunity code that also covers Traxiss (a giant snake, the Yuan-ti Tunnels' Pool of Heroism keeper) and the Giant Snakes, which are not tarrasques; scenario.

Result (2026-12-11): `actors.PSI_IMMUNE_DS2_NAMES` (Tarrasque, Bit o'Tarrasque) gets the 0xCD Protection:SecondaryType 14 in `ds2_defenses`; the Beasthead Giant (the only giant in DS1/DS2) gets a save in the book, not immunity, so it is left to [beasthead-giant-psionic-save](/tasks/beasthead-giant-psionic-save.md). `harness.py --prove ds2_tarrasque_psionic_immunity`: main's game FAIL (Ego Whip puts the tarrasque to sleep), this build PASS 5/5.

## Done when
The decision is recorded and, if "book", those monsters ignore the psionic SPLs.

## Decision (user, 2026-12-11)
Book: the tarrasques (DS2 Tarrasque, record 430, and Bit o'Tarrasque, record 14) and desert giants get the psionic immunity. The books say the tarrasque is "immune to ... all psionics" and the desert giants "resistant to all psionics"; check the MC p46 wording for whether "resistant" means a save bonus rather than immunity, and build that if so.

MC p46 wording (checked 2026-12-11, pdftotext of `2e pdfs/Dark Sun - Monstrous Compendium.pdf`): "Desert giants are naturally resistant to all types of psionics. When attacked psionically, a desert giant may save versus spells to totally negate the effect." Beasthead giants "possess the same resistance to psionic powers that desert giants do" (stat block: Nil). So it is a save, not immunity. DS1/DS2 have no desert giants; the only giant is DS2's Beasthead Giant. GemRB has no per-attack save protection (0xCD is all or nothing, `EffectQueue.cpp`), so the giant's save is filed as [beasthead-giant-psionic-save](/tasks/beasthead-giant-psionic-save.md) with the options for the user.

Note (user, 2026-12-11): in DS2 the tarrasque regenerates if the final tasks after its defeat take too long, but the user doesn't remember it being visible on screen while it regenerates. Bit o'Tarrasque (record 14, 21 HP, 1d2) is placed only in Limbo (region 255) and no DS2 script found so far names its object (922), so it may never be fought. Give it the immunity anyway (cheap, and right if a script does bring it in).
