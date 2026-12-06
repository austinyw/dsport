---
type: task
title: 'Spells: DS1 casting from known spells (casts per level, no memorising) and spell picks at level-up'
description: 'DS1 casters do not memorise: they cast any known spell up to a number of casts per spell level per rest, and pick new known spells in a Training box at level-up. The port uses BG2 memorisation, and BG2 priests know every spell of their level.'
status: draft
task_state: rejected
priority: 3
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/GUIScripts/darksun, tools/rules.py, tests/scenarios]
tags: [rules, spells, ds1, user-decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Spells: DS1 casting from known spells (casts per level, no memorising) and spell picks at level-up

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## DS1 (sources)
- Manual PDF p9: "The maximum number of spells that the player character can cast before resting is determined by his or her level" (table on printed page 91; the same counts as the port's `MXSPL*`).
- Manual PDF p5 (Training): at a level-up "a box appears with all the icons depicting the spells or psionics you may learn ... To pick a new psionic or spell, click on its icon."
- Not decoded: which classes pick (preservers only, or priests too) and how many per level. Look in DSUN.EXE's level-up module and at an opends save's known-spell bits (cf. DS2 `SPST` in [Dark Sun data formats](/reference/dark-sun-data-formats.md)).

## GemRB route
GemRB has a sorcerer-style book for any book type (`Spellbook::sorcerer`; `Spellbook.cpp`: "it is possible to have sorcerer type spellbooks for any spellbook type"): casting spends a count per level from any known spell. Check how a class gets that book type and whether the shared level-up screen offers picks for it.

## Question for the user (before building)
The policy says DS where DS1 has a system, so the default is DS1's model. Confirm it, or keep BG2 memorisation for its tactics.

## Done when
A preserver and a cleric cast any known spell up to the DS1 count per level, a rest restores the counts, and level-up offers the DS1 picks; a scenario checks it.

## Rejected (user, 2026-12-06)
Keep memorisation. The user: in the Dark Sun setting rules preservers and defilers memorise their daily spells. Confirmed in the Campaign Setting Revised and Expanded (`dark-sun-campaign-setting-revised-and-expanded`) p160: the energy for spells is gathered "during the same period of time as a wizard is memorizing his spells"; a preserver always gets the full number of spells per level, a defiler makes an Intelligence check by terrain (TABLE XVII: one spell fewer per level on a failure, up to three more on Int-8 or lower in lush terrain). The port keeps BG2-style memorisation.
