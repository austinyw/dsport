---
type: task
title: 'Raise Dead: give the player a way to cast it (PC priest or a healer raise)'
description: 'DSSP136 exists (raise-dead-con-loss) but nothing in the game casts it: no PC spellcasting and no healer sells it, so a dead PC stays dead.'
status: draft
task_state: proposed
priority: 4
size: M
parent: raise-dead-con-loss
depends_on: []
touches: [tools/translate/stores.py, tools/spells.py, tests/scenarios]
tags: [rules, death, spells, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Raise Dead: give the player a way to cast it

**Opened (agent, 2026-12-10):** follow-up of [raise-dead-con-loss](/tasks/raise-dead-con-loss.md).

## Why
`DSSP136` (Raise Dead, with the survival roll and the CON loss) is built and proven by scenario `raise_dead_con`, but only `GemRB.ApplySpell` reaches it: PCs cannot cast priest spells yet and Linara's Healing service (ST000118, `tools/translate/stores.py` HEALERS) sells only the five cures. The user's decision (2026-12-06) asked for "a raise spell in the port first (or a temple raise)".

## Do
- Decide with the user: a PC cleric's level-5 spell (waits for PC spellcasting), a healer raise (DS1's Linara does not raise; adding it is a port choice and a price), or both.
- GemRB's store raise (`GUISTORE.py` BuyHeal) casts with the store owner as caster for a target type 3 spell; DSSP136's header is type 3. A store scenario needs a dead PC selected in the store.
- Switch scenario `raise_dead_con` from its `ForceSpellRES` stand-in (accepted by the user only until this task lands, 2026-12-10) to the real cast path this task adds.
- Not decoded / not ported: the 2e time limit (one day dead per caster level, PHB p491) and the bed rest after a raise.
