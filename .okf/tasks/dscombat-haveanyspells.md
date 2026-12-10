---
type: task
title: 'Creature spell AI: gate the spell roll with HaveAnySpells() now that it works'
description: 'tools/dscombat.py avoids HaveAnySpells() because 0.9.5 always returned false (upstream-haveanyspells, GemRB #2632); with #2632 on ship-install, decide whether the OR(n) HaveSpellRES gate becomes HaveAnySpells() and drop the workaround comment.'
status: draft
task_state: done
verify: [creature_spell_pick, creature_spell_touch, bout_pacing]
priority: 5
size: S
depends_on: [/tasks/ship-merged-upstream-fixes-1206.md]
touches: [tools/dscombat.py]
tags: [combat, gemrb]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-07T00:00:00Z
---

# Creature spell AI: HaveAnySpells() for the roll gate

## Context
- `tools/dscombat.py` `baf()` opens the spell roll with `OR(<n>) HaveSpellRES("DSSPnnn")...` and a comment: "not HaveAnySpells(): GemRB's (Spellbook::HaveSpell("", 0)) matches memorised spells against an empty resref, so it is always false (upstream-haveanyspells)".
- GemRB #2632 (merged 2026-12-06) fixes that; it is on `ship-install` since [ship-merged-upstream-fixes-1206](/tasks/ship-merged-upstream-fixes-1206.md). Per [Port decisions](/decisions/port-decisions.md) "GemRB version", the workaround goes now.
- Not a pure swap: the OR names only the castable `DSSP*` spells of this game, while `HaveAnySpells()` is true for any usable memorised spell. Check whether a DS creature can memorise anything else (innates, items' spells); if so keep the OR and only rewrite the comment, else use `HaveAnySpells()` (one trigger instead of an OR of up to n).

## Result (2026-12-10)
Kept the `OR(n) HaveSpellRES` gate and rewrote the comment with the reason; the generated `DSCOMBAT.baf` (DS1, DS2) is byte-identical (`dscombat.py --check`: current). Scan of the built CREs (`work/<game>/merged/bin/override`, `creature_spells.dump`): DS1 28 casters, 1 memorises a non-castable spell (DSSP098 Cause Disease, weight 0); DS2 34 casters, 26 memorise non-castable spells (heals 171/195/211, weight-0 spells such as 141 x18, 189 x17, 131 x10, 152 x10); none starts with only non-castable ones. `HaveAnySpells()` would stay true after the castable spells are spent, so block R would rerun each round with nothing to roll and reset `DSCASTRD`, which the DS1 psionic draw (`psi_blocks`) also needs. Doc: `.okf/gameplay/creature-spell-sets.md` "How the script rolls".

## Done when
`baf()` uses `HaveAnySpells()` (or keeps the OR with the stated reason), the workaround comment is gone, and the creature-spell scenarios pass on `ship-install` (`harness.py --all`).
