---
type: task
title: 'Raise Dead: DS1 costs 1 CON per raise, and CON caps the raises'
description: 'In DS1 each successful raise costs the raised character 1 point of Constitution, and Constitution limits how often a character can be raised. The port has no raise spell yet; BG2''s costs no CON.'
status: draft
task_state: proposed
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
