---
type: task
title: 'Psionics: keep power ranks with their PC when party slots shift'
description: 'DSPsionics stores ranks as GLOBAL DSPR<party slot>_<power>; GemRB''s opcode 134 petrification (the port''s Prismatic Spray / Wall) runs LeaveParty and shifts the later members down a slot, so their ranks (and DSDeathBand''s DSKO_N<slot>) then belong to another PC.'
status: draft
task_state: proposed
parent: psionics-pregen-ranks
priority: 7
size: S
depends_on: [/tasks/psionics-power-ranks.md]
touches: [gemrb/GUIScripts/darksun/DSPsionics.py, gemrb/GUIScripts/darksun/DSDeathBand.py, tests/scenarios]
tags: [psionics, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T12:00:00Z
---

# Psionics: keep power ranks with their PC when party slots shift

**Opened (agent, 2026-12-12):** found by [psionics-pregen-ranks](/tasks/psionics-pregen-ranks.md).

## Finding
`DSPsionics.Rank` reads GLOBAL `DSPR<party slot>_<power id>` ([DS1 psionics](/gameplay/psionics.md) "Port ranks and party slots"). No translated script joins or leaves the party and the DS2 roster is picked only at a new game, but `tools/spells.py` gives Prismatic Spray (91) and Prismatic Wall (101) opcode 134, and GemRB's `fx_set_petrified_state` runs `LeaveParty` on a PC (pitfalls.md, ds2-request-conditions). Members after the petrified one move down a slot and inherit the wrong ranks; `DSKO_N<slot>` has the same problem.

## Why
A rank raised by a level-up pick silently moves to another PC (wrong power check scores), only after a rare petrification, so nobody would notice the cause.

## Do
- Check with gemrb-live whether a creature in either game can cast 91 / 101 at the party (spell sets), and confirm that opcode 134 on a PC shifts `GetPartySize` slots.
- If reachable: key ranks by something that stays with the actor (e.g. its script name / a stat), or move the ranks when the party shrinks (the DSPsionics timer can notice the party change); do the same for `DSKO_N`, or switch 91 / 101 to the 109 hold as DS2 condition 70 already does.

## Done when
A scenario petrifies Player2 of a party with a raised rank on Player3 and the rank stays with that PC.

## Justification
Ranks are now real (psionics-power-ranks); the slot key is their only known way to go wrong.
