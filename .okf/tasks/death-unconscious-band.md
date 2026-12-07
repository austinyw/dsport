---
type: task
title: 'Death: DS1 knocks a PC out at 0 HP and kills at -10; the port kills at 0'
description: 'DS1: 0 HP = unconscious (dying), -10 or less = dead, and damage of HP + 10 or more kills outright. GemRB (BG2) kills at 0 HP. The user decides which way the port goes; then build it.'
status: draft
task_state: done
priority: 3
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/GUIScripts/darksun, gemrb/baf/DSDEATH.baf, tests/scenarios/death_unconscious_band.json]
verify: [death_unconscious_band]
tags: [rules, death, ds1, user-decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Death: DS1 knocks a PC out at 0 HP and kills at -10; the port kills at 0

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## DS1 (sources)
- Manual PDF p15: "If the hit points reach 0, the character falls unconscious. If the hit points reach -10 or less, the character dies."
- opends `combat-flow.md` section 7 (`apply_damage`, DS1 file 0x5859a): HP floors at 0; `amount >= hp + 10` -> dead (status 5), `amount >= hp` -> dying (status 3).
- Not decoded: how a dying PC comes back (healing, end of combat, rest) and whether a dying PC bleeds.

## Question for the user
The policy says DS numbers where DS1 has them, and also "at least as deadly as DS1". DS1's band is softer than the port's death at 0. Choose: DS1's band (unconscious at 0, dead at -10 or from one big hit), or keep BG2's death at 0.

## GemRB route (if DS)
GemRB has no dying state for BG2-style games. Options: a permanent MinHP 1 effect plus a helpless state at 1 HP, removed when the overkill reaches 10; or an upstream option. Scenario: a PC hit to 0 falls unconscious and gets up when healed; one hit 10 past 0 dies.

## Decision (user, 2026-12-06)
Follow DS1: a PC at 0 HP is knocked out (unconscious, skips its turns), and dies at -10 HP. Build that (and decide in the task how HP between 0 and -9 recovers, e.g. healing brings them back); BG2's death at 0 goes.
