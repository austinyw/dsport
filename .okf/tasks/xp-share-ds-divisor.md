---
type: task
title: 'Kill XP: divide by every party member, pay only the living (DS1 rule)'
description: 'DS1 divides a hostile''s XP by all occupied party slots (dead included) and pays only members with status <= 2, so a dead member''s share is lost; GemRB divides among the living. Make the port match without shipping our own GemRB.'
status: draft
task_state: done
priority: 5
size: M
parent: xp-share-dead-members
depends_on: []
touches: [.okf/decisions/ds-vs-gemrb.md]
tags: [rules, xp, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Kill XP: divide by every party member, pay only the living (DS1 rule)

**Opened (agent, 2026-12-06):** from [xp-share-dead-members](/tasks/xp-share-dead-members.md); see the XP sharing row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## What DS1 does (decoded 2026-12-06, DS1 DSUN.EXE)
- `award_monster_xp` (ovr5 local 0x25f2, file 0x592b2): returns unless the dead combatant's allegiance (+0x1d) is 2 (hostile); `each = charrec[+4] / party_count()`; calls the payer for slots 0..3 unconditionally.
- `party_count` = far call `0x508:0x3e` = ovr segment 10 entry 6 (file 0x5ea09): counts slots 0-3 whose STATE slot-table byte `0x360:0xc36 + 3*i` is non-zero. No status test, so dead members count.
- Payer = `0x568:0x5c` = ovr segment 22 entry 12 (file 0x6b817): skips an empty slot, skips when combat status `+0x1c > 2` (3 dying, 5 dead, 8 annihilated), needs allegiance bit `+0x1d & 1`; divides again by `0x628:0x2f` (per-PC count, presumably classes); adds to charrec +0 (XP), caps at 2,000,000,000, raises charrec +4 if exceeded.
- Also: DS1 awards on every hostile death from `apply_damage` regardless of who killed it; GemRB `Actor::CheckOnDeath` grants only on party (or summon/familiar) kills.
- Not decoded: whether a dead PC keeps a non-zero slot-table byte until removed (assumed yes, since DS1 can raise the dead).

## GemRB
`Game::ShareXP` (`core/Game.cpp:1248`): `individual = xp / GetPartySize(true)`, skips `STATE_DEAD`. No option to divide by the whole party.

## Answer (user, 2026-12-07)
**Option 1: keep GemRB's rule.** The living members split the full kill XP; no death scripts, no engine option. Nothing to build: this task is closed, the gap from DS1 recorded in [Port decisions](/decisions/port-decisions.md).

## Question for the user (answered above)
GemRB `Game::ShareXP` always divides kill XP by living party members (`GetPartySize(true)`) and has no flag to include dead members in the divisor (losing their share as DS1 does). Which approach do you want?
1. **Keep GemRB's rule** (living members split the full kill XP — no engine change or parallel script).
2. **Generated death script** on DS creatures (zero out `CRE` XP or adjust on death via script so living PCs each get `XP / party_size`).
3. **Upstream GemRB option** (file an upstream PR to add a configurable divisor flag).

## Do
Once decided: either record the decision in `ds-vs-gemrb.md` (option 1), implement the death script + scenario (4 PCs, one dead, kill a hostile, living PCs each get XP/4) (option 2), or file the upstream PR task pair (option 3).
