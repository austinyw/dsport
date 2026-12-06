---
type: task
title: 'Raise Dead: DS1 costs 1 CON per raise, and CON caps the raises'
description: 'In DS1 each successful raise costs the raised character 1 point of Constitution, and Constitution limits how often a character can be raised. The port has no raise spell yet; BG2''s costs no CON.'
status: draft
task_state: open
priority: 4
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [tools/spells.py, tests/scenarios]
tags: [rules, death, spells, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Raise Dead: DS1 costs 1 CON per raise, and CON caps the raises

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## DS1 (sources)
- Manual PDF p10: "A character's Constitution also determines the maximum number of times that character can be raised from the dead. Every time a character is successfully resurrected, 1 point of Constitution is lost."
- Spell: RAISE DEAD, SPIN 136, priest level 5 (opends `spell-catalogue-ds1.md`).
- Cluebook PDF p59: the healing chamber in the Wyrm (Tanelyv's area) "is the only place (until the Genie is discovered at the finale) that a character can be resurrected without losing Constitution points."
- Not decoded: the exact cap (2e uses resurrection survival by CON) and whether a raise can fail.

## Do
Convert RAISE DEAD (`tools/spells.py`) with GemRB's raise opcode plus a permanent CON -1; count raises (a stat or variable) and refuse past the cap. Check the Wyrm chamber and the Genie wish raise without the loss. Scenario.

## What the 2e rules say (2026-12-06, for the user's decision)
- Campaign Setting Revised and Expanded (`dark-sun-campaign-setting-revised-and-expanded`) p137, Table II: Constitution: "All of the rules concerning the Constitution score presented in the Player's Handbook apply to the DARK SUN setting", with Athas's own table: resurrection survival 40% at CON 3 up to 99% at CON 19+ (e.g. 75% at 10, 90% at 13, 94% at 15, 98% at 18).
- Core 2e (Player's Handbook; from knowledge, not in the library): a raised or resurrected character must pass the resurrection survival roll or stay dead for good; each raise permanently costs 1 point of Constitution; a character can be raised at most as many times as their starting Constitution score.
- So DS1's rule (1 CON per raise, CON caps the raises) is the 2e rule; 2e adds the survival roll. The port has no raise spell yet.

## Decision (user, 2026-12-06)
Promoted, with the books' rules as the reference: the resurrection survival roll from the Campaign Setting's Table II (p137, by Constitution), 1 Constitution lost per raise, and no more raises than the character's starting Constitution. Needs a raise spell in the port first (or a temple raise); file that if it is missing.

## Checked in the Player's Handbook (`tsr-2101-player-s-handbook`) (2026-12-06)
- p491, Raise Dead (priest 5th, necromantic sphere): "The raised person must roll a successful resurrection survival check to survive the ordeal (see Table 3: Constitution) and loses 1 point of Constitution." "A character's starting Constitution is an absolute limit to the number of times he can be revived by this means." The raised person "has 1 hit point when raised" and needs "one full day of rest in bed for each day or fraction he was dead". Time limit: one day dead per priest level. Races: dwarf, gnome, half-elf, halfling or human, others at the DM's option (decide Athas's elves, half-giants, muls, thri-kreen).
- p32 and p214: the survival roll uses the current Constitution; a failed roll means dead for good ("Only divine intervention can bring such a character back again").
- On Athas use the Campaign Setting's Table II (p137) survival percentages instead of the PHB's Table 3.
