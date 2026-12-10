---
type: task
title: 'Free raises: the Wyrm healing chamber and the Genie (no CON loss)'
description: 'Cluebook p59: the healing chamber in the Wyrm (Tanelyv) and the Genie at the finale raise without the CON loss; check what their DS1 scripts do and how the port converts them.'
status: draft
task_state: proposed
priority: 5
size: S
parent: raise-dead-con-loss
depends_on: []
touches: [tools/translate, tests/scenarios]
tags: [rules, death, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Free raises: the Wyrm healing chamber and the Genie

**Opened (agent, 2026-12-10):** follow-up of [raise-dead-con-loss](/tasks/raise-dead-con-loss.md), which ported Raise Dead's CON cost but not these.

## Why
Cluebook PDF p59: the Wyrm's healing chamber (Tanelyv's area) "is the only place (until the Genie is discovered at the finale) that a character can be resurrected without losing Constitution points". The translator maps DS's REST_RAISE request to `RestParty()` and notes "GemRB has no action that raises the dead" (`.okf/translation/translator-internals.md`, REQUEST codes), so a dead PC is likely not raised there in the port.

## Do
Find the chamber's and the Genie's GPL (which request raises the fallen), check the built BAF in-game with a dead PC, and if they do not raise, convert them to a free raise (e.g. an `ApplySpellRES` of a raise-only SPL: opcode 32, no CON loss, no survival roll, as DS1 has none there). Scenario.
