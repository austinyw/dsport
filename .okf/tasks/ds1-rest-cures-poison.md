---
type: task
title: 'DS1 rest side effects: cleric/druid cures and the poison hit on rest'
description: 'DSUN.EXE''s rest also cures conditions when the party has a cleric or druid of level 5+ (druid 7+ for poison) and hits a member who is poisoned when the rest starts for 1000 damage. The port''s RestParty does neither. Check the poison hit more closely, then port the cures (and the hit if it holds).'
status: draft
task_state: proposed
parent: rest-healing-ds1-decode
priority: 5
size: M
touches: [tools/bafbuild.py, gemrb/override, tests/scenarios]
tags: [rules, rest, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# DS1 rest side effects: cleric/druid cures and the poison hit on rest

**Opened (agent, 2026-12-10)** from [rest-healing-ds1-decode](/tasks/rest-healing-ds1-decode.md). That task decoded DS1's rest (DSUN.EXE segment 38 entry 0, file 0x8066d) and found that its HP rule matches GemRB's full heal. Two other parts of the rest are not in the port.

**Why:** the user's rule is "at least as deadly as DS1" ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Lethality check"). A poisoned party that rests is much worse off in DS1. The cures are DS1's "cure spells are cast on the wounded automatically" (M p5).

## What the decode found (`ndisasm -b16 -e 0x8066d`)
- Loop 1 over the party: for each member with status 1 (well), `[bp-0x10]` = the best value of `0x5b8:0xb1` and `[bp-0x12]` = the best of `0x5b8:0xb6`. yuan-ti `GameWorld.Rest` reads these as the best cleric and best druid level.
- Loop 2, per member: `0x598:0x25` copies the member's condition flags into `[bp-0xa]` first. Then, with cleric >= 5, it calls the local helper 0x809a2 with effect codes 0x60, 0x67 and 0x69; with druid >= 5 it does the same; with druid >= 7 it also uses 0x76. yuan-ti reads these as ending disease, curse and paralysis (5+) and poison (druid 7+).
- At 0x963: if bit 8 of `[bp-6]` (the flags copied *before* the cures) is set, it calls `0x4e0:0x61(member, 1000)`. yuan-ti reads this as `Hurt(member, 1000)` for a poisoned member (its 612E:18DA). Not checked: whether `0x4e0:0x61` checks the poison again (if it does, a druid 7+ cure saves the member) or applies 1000 damage outright.

## Do
- Decode `0x4e0:0x61` and helper 0x809a2 far enough to confirm the poison hit and what the effect codes 0x60/0x67/0x69/0x76 cure. Check how poison is ported (`kb.py poison`).
- If it holds, put the poison hit to the user (needs-user): it kills a poisoned PC who rests, which is harsh but is DS1's rule.
- Port the cures: after `RestParty()` in `bafbuild.rest_ring_block` (and the DSStore inn rest), cure the conditions when a party member has the class level. Add a scenario.

## Done when
The poison hit is confirmed or ruled out, the user's choice on it is recorded, and a fire ring rest cures what DS1 cures (scenario).
