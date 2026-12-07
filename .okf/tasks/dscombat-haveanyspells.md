---
type: task
title: 'Creature spell AI: gate the spell roll with HaveAnySpells() now that it works'
description: 'tools/dscombat.py avoids HaveAnySpells() because 0.9.5 always returned false (upstream-haveanyspells, GemRB #2632); with #2632 on ship-install, decide whether the OR(n) HaveSpellRES gate becomes HaveAnySpells() and drop the workaround comment.'
status: draft
task_state: open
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

## Done when
`baf()` uses `HaveAnySpells()` (or keeps the OR with the stated reason), the workaround comment is gone, and the creature-spell scenarios pass on `ship-install` (`harness.py --all`).
