---
type: task
title: 'Combat: DS1 flank bonus and thief backstab from behind'
description: 'DS1 gives +2 to hit when an attacker strikes from the direction the target was last hit from; a thief there with a small weapon gets another +2 and backstab damage. GemRB has no flank bonus and backstabs only from invisibility.'
status: draft
task_state: proposed
priority: 4
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/override, tests/scenarios]
tags: [rules, combat, thief, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Combat: DS1 flank bonus and thief backstab from behind

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## Sources
- opends `combat-flow.md` section 5: `dir = (distance(attacker,target) + 4) mod 8`; if the target was last struck from that direction, THAC0 -= 2; if the attacker is a thief, in melee, with a weapon whose ITR1 +4 <= 40, THAC0 -= 2 more and backstab: damage x ((thief level - 1) / 4 + 2), at most x5 (local 0x2904).
- GemRB: backstab needs invisibility unless the "always backstab" option or opcode is set; the multipliers come from `backstab.2da`.

## Do
Pick the nearest GemRB form (e.g. `backstab.2da` with DS1's multipliers and GemRB's behind-the-target test standing in for "same direction"); ask the user only if the result changes play a lot. Scenario: a thief attacking from behind gets the DS1 multiplier.
