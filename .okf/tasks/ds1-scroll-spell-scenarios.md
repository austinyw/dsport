---
type: task
title: 'DS1: scenarios for the scroll spells (summons, self buffs, Color Spray)'
description: 'The 18 scroll SPLs from ds1-scroll-spells-spl are checked by spells.py --selftest and the copyable-scroll step only; no scenario casts them in GemRB.'
status: draft
task_state: proposed
parent: ds1-scroll-spells-spl
priority: 5
size: M
touches: [tests/scenarios]
tags: [spells, tests]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1: scenarios for the scroll spells

## Context
[ds1-scroll-spells-spl](/tasks/ds1-scroll-spells-spl.md) converted the 18 DS1 wizard scroll spells without an SPL (see [creature spell sets](/gameplay/creature-spell-sets.md) "DS1 scroll spells"). Their bytes are self-tested, but nothing checks in GemRB that:
- Monster Summoning III (DSSP066) brings exactly one of D1C00053/00156/00160 as an ally and it vanishes after 4+L rounds (opcode 67 probability ranges on the shared roll, `CreateUnsummonEffect`);
- Summon Shadow (DSSP067) brings D1C00153 (its CRE is built only for the summons);
- the self spells (Mirror Image, Spirit Armor, Fire Shield, Minor Globe) land on the caster from both the SPL and the scroll's cast header (target 5);
- Color Spray's fixed 160 cone (DSPC160, shared with Cone of Cold level 4) holds who it should.

## Approach
One scenario per group, like `spell_area_line_cone` / `scroll_learning`: cast with `SpellRES` / use the scroll, then read the targets' state.

## Done when
The scenarios pass and each finding that differs from the expectation is fixed or filed.
