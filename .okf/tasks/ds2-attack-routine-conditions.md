---
type: task
title: 'DS2 attack routine: condition 4 and the melee penalty 0x5DE34'
description: 'DS2''s who-hits routine drops the weapon enchantment from to-hit (and damage) under condition 4 and adds a melee penalty from 0x98:0x2D9; identify both and port them if they matter.'
status: draft
task_state: proposed
parent: ds2-weapon-to-hit-rule
priority: 8
size: S
depends_on: []
touches: [tools/items.py]
tags: [ds2, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2 attack routine: condition 4 and the melee penalty

**Opened (agent, 2026-12-12):** follow-up of [ds2-weapon-to-hit-rule](/tasks/ds2-weapon-to-hit-rule.md) (see its Evidence). In DS2's DSUN.EXE ovr4, file 0x5C742 calls `0x608:0x20` (the ovr24 condition check) with condition 4 on the attacker: when set, the enchantment (+0x16) is not added to to-hit; the hit roll 0x5CF2B does the same for the damage enchantment, for the attacker or the target. A melee attack also adds local 0x5DE34: minus `0x98:0x2D9`(file 0x1D329) of the attack's slot entry, floored at 0, unless the attacker's charrec +0x10 has 0x200.

**Justification:** if condition 4 is a common spell state (e.g. an anti-magic or negation effect) or 0x5DE34 is a two-weapon/encumbrance penalty, the port's DS2 fights hit more often than DS2's.

## Do
- Name condition 4 (DS2 spell/condition tables, `creature-spell-sets.md` "DS2 durations") and what `0x98:0x2D9` returns.
- Port each one that a DS2 player meets, or record why not.

## Done when
Both are identified with evidence here, and ported (with a DS2 scenario) or closed as not reachable.
