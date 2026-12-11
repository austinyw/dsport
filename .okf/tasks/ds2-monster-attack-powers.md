---
type: task
title: 'DS2 monster attack powers: breath, engulf and on-hit effects from the combat +0xE code'
description: 'DS2.EXE maps the special-attack byte to innate MONS powers (drake breath, elemental engulf, mind blast, umber hulk confusion, on-hit paralysis/burning); give the DS2 CREs those powers.'
status: draft
task_state: in-progress
parent: ds2-special-defense-decode
priority: 5
size: M
depends_on: [ds2-special-defense-decode.md]
touches: [tools/actors.py, tools/build_ds2.py, tools/spells.py, tests/scenarios]
tags: [ds2, creatures, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T14:00:00Z
---

# DS2 monster attack powers

**Opened (agent, 2026-12-10):** follow-up of [ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md).

## Why
[ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md) found that combat +0xE is a monster power code. DS2.EXE ovr29+0x149 maps it to the catalogue's innate `MONS270-319` powers, by mode:
- mode 0: the creature's own power (Fire Drake 4d10 fire breath, Mind Flayer psionic blast, Umber Hulk confusion, elementals' engulf);
- modes 1-3: on-hit effects by attack index (No Attacks, Cannot Move, Burning, Paralyzed, Petrified, Bitten);
- mode 4: a retaliation (Magma Golem).

The tables are in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md), "DS2 codes in DS2.EXE". Without these powers, the DS2 drakes, golems, elementals, mind flayers and the umber hulk fight with weapons only.

## Do
1. Check which MONS powers the DS2 spell/SPL build already writes (`spells.py`, `DSSP<id>`). Write the missing ones from the catalogue rows.
2. Mode 0: give each code's creatures the power as an innate spell for their AI to cast. Modes 1-3: add on-hit effects (BG2: a weapon or creature effect on hit). Note the mode 2 `DS:0x420E` condition and the mode 4 bug as kept or dropped, with the reason.
3. DS2 scenario: a Fire Drake breathes fire at the party.

## Done when
Every code with a creature in `extract/ds2/records/monsters.json` has its power (or a written reason why not), and the scenario passes (`--ds2`).
