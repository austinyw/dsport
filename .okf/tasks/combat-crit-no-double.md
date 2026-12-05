---
type: task
title: 'Combat: a natural 20 hits but does not double damage (DS1)'
description: 'In DS1 a natural 20 always hits and a natural 1 always misses, with no damage doubling. GemRB doubles the damage on a natural 20.'
status: draft
task_state: proposed
priority: 4
size: S
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/override, tests/scenarios]
tags: [rules, combat, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Combat: a natural 20 hits but does not double damage (DS1)

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## Sources
- opends `combat-flow.md` section 5 (`apply_hit`, DS1 file 0x5873a): `nat 20 -> hit (crit path); nat 1 -> miss`; damage is `roll_dice` (+ backstab). The `dmg*2` passed to `apply_damage` is halved inside (display parity), not a critical.
- [Character rules](/gameplay/character-rules.md), Luck: "A critical hit (natural 20) still doubles the damage."

## Do
Find how GemRB can turn off critical damage for every attacker (an option, a table, a crit-immunity effect on every creature, or an upstream option) and apply it. Tell [rules-lethality-pass](/tasks/rules-lethality-pass.md) the effect. Scenario: a forced natural 20 deals normal damage.
