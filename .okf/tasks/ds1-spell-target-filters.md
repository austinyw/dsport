---
type: task
title: 'DS1: the other spell target filters (Hold/Charm Person, Dismissal, Haste/Slow sides)'
description: 'DSUN.EXE 80F5:1CF7 limits more spells than Hold Undead: Hold Person/Charm Person to races 1-7, Charm Person or Mammal also 12, Dismissal/Abjure race 14, Haste the caster side, Slow/Curse/Minor Malison the other side, Bless/Aid caster side with no enemy beside. The port applies them to anyone.'
status: draft
task_state: open
parent: ds1-hold-undead-only
priority: 4
size: M
touches: [tools/spells.py, tools/actors.py]
tags: [rules, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1: the other spell target filters

## Context
[ds1-hold-undead-only](/tasks/ds1-hold-undead-only.md) ported the undead filter of DSUN.EXE `80F5:1CF7` (yuan-ti `SpellRules.TargetFilters`, `Battle.Effects.Reaches`) for Hold Undead by CRE GENERAL 4 and opcode 185's IDS match. The same table limits: effects 3, 31, 87 (Hold Person, Charm Person...) to races 1-7; 83 to races 1-7 and 12; 61, 108 to race 14; 30 to the caster's side; 35, 38, 71 to the other side; 70, 81 to the caster's side with no enemy within 28 sixteenths. The port's SPLs (e.g. Hold Person opcode 175, any creature) take everyone.

## Why
DS1 rules: a Hold Person on a monster does nothing in DS1 but holds it in the port, which makes these spells much stronger against monsters.

## Approach
1. Map DS race to a CRE stat the effects can match (CRE RACE byte, IDS 4, or a set of values), or wrap the effect in opcode 318/324 immunities per race.
2. Side filters: projectile/effect target flags (EA match, IDS 2) where GemRB supports them.

## Done when
A scenario shows Hold Person holding a human and not a non-person monster; the side filters as far as GemRB allows.

## Decision (user, 2026-12-11)
Go by the 2e book rules: each spell's targets follow its description in the Player's Handbook (`D:\Downloads\gemrb\2e pdfs\TSR 2101 - Player's Handbook.pdf`; DS books first where they change a spell), not DSUN.EXE's table where the two differ. E.g. Hold Person / Charm Person: humans, demihumans and humanoids (book) against DS races 1-7 (DS1); Haste / Slow: the creatures in the area (book) against one side (DS1). Record each spell's book rule and page in the task, then build those filters as far as GemRB allows.
