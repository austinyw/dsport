---
type: task
title: 'DS2: Anti Magic Shell and Disjunction (condition 4)'
description: 'Port DS2 spells 69 Anti Magic Shell and 108 Mordenkainen''s Disjunction (effect byte 4, condition 4), with DSUN''s rule that a shelled attacker loses its weapon enchantment to-hit and either side shelled loses the damage enchantment.'
status: draft
task_state: proposed
parent: ds2-attack-routine-conditions
priority: 8
size: M
depends_on: []
touches: [tools/spells.py, tests/scenarios/]
tags: [ds2, spells, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: Anti Magic Shell and Disjunction (condition 4)

**Opened (agent, 2026-12-12):** follow-up of [ds2-attack-routine-conditions](/tasks/ds2-attack-routine-conditions.md) (see its Evidence). DS2's condition 4 is "Anti Magic Shell", set only by SPIN 69 ANTI MAGIC SHELL (wizard 6, 1 turn a level) and 108 MORDENKAINEN'S DISJUNCTION (wizard 9, instant, effect byte 4 too). Neither is in `spells.DS2_SPELLS`: no creature set, roster book or scroll has them, so only a DS2 preserver's level-up pick (level 12+, cap 15) reaches them, and the port cannot offer one with no SPL. In DSUN's who-hits routine (ovr4 0x5C742, hit roll 0x5CF2B), condition 4 on the attacker drops the weapon enchantment from to-hit, and on the attacker or the target drops the damage enchantment.

**Justification:** a late-game DS2 preserver can pick these spells in DS2. In the port they are missing from the level-up spell choice.

## Do
- Check that the port's DS2 level-up offers level 6+ wizard spells from `DS2_SPELLS` at all (if not, this waits on that).
- Write SPLs for 69 (and 108: trace what DSUN does with an instant effect-4 spell first, e.g. ovr10's add path) from the catalogue rows.
- The enchantment rule: GemRB has no "ignore enchantment" state; consider opcode 120 (immunity to weapons by enchantment) or a to-hit/damage penalty equal to the weapon's enchantment, and record what is not expressible.
- DS2 scenario: a shelled attacker's to-hit/damage vs unshelled.

## Done when
69 (and 108 if DSUN's effect is traced) are in DS2_SPELLS with a passing DS2 scenario, or the task records why not.
