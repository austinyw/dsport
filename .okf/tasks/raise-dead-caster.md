---
type: task
title: 'Raise Dead: a PC priest casts it from the action bar'
description: 'DSSP136 exists (raise-dead-con-loss) but nothing in the game casts it: no PC spellcasting and no healer sells it, so a dead PC stays dead.'
status: draft
task_state: done
priority: 4
size: M
parent: raise-dead-con-loss
depends_on: []
touches: [tools/spells.py, gemrb/GUIScripts/darksun, tests/scenarios/raise_dead_con.json]
tags: [rules, death, spells, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Raise Dead: give the player a way to cast it

**Opened (agent, 2026-12-10):** follow-up of [raise-dead-con-loss](/tasks/raise-dead-con-loss.md).

## Why
`DSSP136` (Raise Dead, with the survival roll and the CON loss) is built and proven by scenario `raise_dead_con`, but only `GemRB.ApplySpell` reaches it: PCs cannot cast priest spells yet and Linara's Healing service (ST000118, `tools/translate/stores.py` HEALERS) sells only the five cures. The user's decision (2026-12-06) asked for "a raise spell in the port first (or a temple raise)".

## Decision (user, 2026-12-10)
Route 1: a PC priest casts it. No healer raise for now; add one only if playtesting shows parties get stuck.

## Do
- A PC priest (cleric or druid) able to cast priest level 5 knows Raise Dead the way DS1 priests know their spells (the saves show every spell of the castable levels, see [ds1-default-party-uncaptured-books](/tasks/ds1-default-party-uncaptured-books.md)). Check how the port fills a priest's book today (chargen, level-up, pregens) and make sure DSSP136 is in it at that level. If priest books are not filled by that rule yet, that is a separate task.
- It is memorised in the spellbook window ([ui-spellbook-windows](/tasks/ui-spellbook-windows.md)) and cast from the action bar ([ui-action-bar](/tasks/ui-action-bar.md), done) at a dead party member (target type 3).
- Switch scenario `raise_dead_con` from its `ForceSpellRES` stand-in (accepted by the user only until this task lands, 2026-12-10) to that real path. Putting the spell in the caster's book is fine as scenario setup. The memorise and the cast must go through the real clicks: the spellbook, the rest, then the action-bar cast on the corpse.
- Not decoded / not ported: the 2e time limit (one day dead per caster level, PHB p491) and the bed rest after a raise.

## Done when
A priest PC of the right level has Raise Dead, memorises it and casts it from the action bar on a dead party member. `raise_dead_con` drives that path with no `ForceSpellRES`/`ApplySpell`, and both suites pass.

## Closed (user, 2026-12-10)
Marked done by the user with no code change. The user wants no player-castable raise: the only raises are the three DS1 free ones (Wyrm chamber, Genie, Druid of the Howling Wind, `DSRAISEF`). `DSSP136` stays built but unreachable in play, and `raise_dead_con` keeps its `ForceSpellRES` stand-in.
