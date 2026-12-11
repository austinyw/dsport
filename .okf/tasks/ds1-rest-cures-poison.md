---
type: task
title: 'DS1 rest side effects: cleric/druid cures and the poison hit on rest'
description: 'DSUN.EXE''s rest also cures conditions when the party has a cleric or druid of level 5+ (druid 7+ for poison) and hits a member who is poisoned when the rest starts for 1000 damage. The port''s RestParty does neither. Check the poison hit more closely, then port the cures (and the hit if it holds).'
status: draft
task_state: done
verify: [rest_cures_poison, rest_fire_ring, rest_clock]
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

## Findings (agent, 2026-12-11)
Overlay far calls resolve with `ref/opends/tools/ovr-map/ovr-map.py --json`: the call's segment word is a segtab byte offset, record = seg / 8, stub at file `header_size (0x5400) + start_para * 16 + off`, matched against `segments[].entries[].stub_offset` (the 0x5200 in dark-sun-data-formats.md is DS2's header).
- **The poison hit holds.** `0x4e0:0x61` = seg 5 entry 0x18da (file 0x5859a), DS1's plain damage routine: for a creature (`0x360:0xc36` kind 2) damage >= HP + 10 sets status 5 dead (10000+ annihilated, 8), >= HP sets 3 dying at 0 HP, else HP -= damage. No poison test. The rest calls it with 1000 when byte `[bp-6]` & 8 is set, i.e. bit 35 (byte 4 bit 3) of the condition bits `0x598:0x25` (seg 28 entry 0x1864) copied into `[bp-0xa]` before the cures: condition 35 = Poisoned (yuan-ti `Condition.cs`). So a member poisoned when the rest starts dies, whatever the druid cures; with arg 1 (REQUEST 1) the rest also clears condition 35 (`0x598:0x4d(member, 0x23)`), too late as well.
- **The cures.** Helper 0x809a2 casts power `[bp+6]` on the member through `0x5b8:0x20` at the healer's level; the powers are SPIN id - 1 (creature_spells.py): 0x60 Cure Disease (97), 0x67 Remove Curse (104), 0x69 Remove Paralysis (106), 0x76 Neutralize Poison (119). Best cleric = `0x5b8:0xb1` (seg 32 entry 0x32b9), best druid = `0x5b8:0xb6` (entry 0x339b), over status-1 members. yuan-ti `GameWorld.Rest` (`GameWorld.Items.cs:688`) reads it the same way.
- **The port.** GemRB's 8-hour rest moves GameTime on (`Game::AdvanceTime`), so the Poison spell's delayed 1000 damage (DSSP120, 10 rounds) fires at the next effect tick: the hit already happens, no choice is left for the user (as with the full heal in the parent task). Curse (DS1 Curse 71) and paralysis (hold 175/185/109) are timed in the port and run out over the rest; only Cause Disease (opcode 78, timing 1) lasts until cured. So `bafbuild.rest_cure_blocks` adds BALDUR blocks: on `PartyRested()`, a living Player1-6 with `LevelInClassGT(...,4,3|11)` (cleric, druid) applies DSSP097 Cure Disease to every slot. The global script covers every rest: fire rings, DSStore inn rooms, GPL REQUEST 1/4. Neutralize Poison is left out: DS1's poisoned die anyway, and in the port it could remove the delayed damage before it fires. Scenario `rest_cures_poison`.

## Result
Done (2026-12-11): the poison hit is confirmed (plain 1000 damage from conditions noted before the cures) and already happens in the port (Poison's delayed damage fires when the rest passes 8 hours), so there is no choice to put to the user; a living cleric or druid of level 5+ now casts Cure Disease on the party after every rest (BALDUR). Scenario `rest_cures_poison` (proved: FAIL on main, PASS here).

## Done when
The poison hit is confirmed or ruled out, the user's choice on it is recorded, and a fire ring rest cures what DS1 cures (scenario).
