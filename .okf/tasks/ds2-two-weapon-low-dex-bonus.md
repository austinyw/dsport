---
type: task
title: 'DS2: two-weapon to-hit bonus for DEX 1-5 non-rangers'
description: 'DSUN gives a non-ranger who wields two melee weapons +max(0, -DEX reaction adj) to hit (+1..+6 at DEX 5..1); the port applies no two-weapon change. Only a custom half-giant with DEX 3-5 can meet it.'
status: draft
task_state: done
parent: ds2-attack-routine-conditions
priority: 9
size: S
depends_on: []
touches: [tests/scenarios/]
tags: [ds2, combat, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: two-weapon to-hit bonus for DEX 1-5 non-rangers

**Opened (agent, 2026-12-12):** follow-up of [ds2-attack-routine-conditions](/tasks/ds2-attack-routine-conditions.md) (see its Evidence). DS2 DSUN.EXE 0x5DE34, called for a melee attack: when the attacker wields 2+ melee weapons (0x5D73B count) and is not a ranger (charrec +0x10 bit 0x200), to-hit += max(0, -DGROUP 0x84C[DEX]) (2e DEX reaction adjustment), i.e. +1/+2/+3 at DEX 5/4/3. The port applies nothing for dual-wielding (darksun has no `stylbonu.2da`), so it matches DSUN for DEX >= 6. No DS2 monster or roster PC has DEX 1-5; port chargen lets a half-giant (DEX -5) reach 3-5 from a roll of 8-10.

**Justification:** fidelity only for a deliberately weak custom half-giant dual-wielder. The user should decide whether a probable DS2 sign bug (2e's reaction adjustment modifies a two-weapon *penalty*) is worth copying.

## Do
- Decide with the user: copy DSUN's bonus, or keep the port's "no two-weapon change" (record it in `ds-vs-gemrb.md` either way).
- If copying: a darksun `stylbonu.2da` cannot key on DEX, so a GUIScript/effect on equip or DEX change (opcode 278/284 melee to-hit) for non-rangers with an off-hand melee weapon; a DS2 scenario with a DEX 4 half-giant.

## Open questions (worker, 2026-12-12)
The first step is a decision that only the user can make, so the worker made no code changes:
1. Should the port copy DSUN's two-weapon to-hit **bonus** (+1/+2/+3 at DEX 5/4/3, for non-rangers who wield two melee weapons), even though it is probably a DS2 sign bug (2e uses the reaction adjustment to change a *penalty*)? Or should it keep the current behaviour, with no two-weapon change?
2. Whichever answer, a worker records it in `ds-vs-gemrb.md`. If the answer is "copy", a worker builds it as described under Do (GUIScript/effect with opcode 278/284 and a DS2 scenario using a DEX 4 half-giant and a ranger).

Reply with "copy" or "keep" and set `task_state: open`.

## Done when
The decision is recorded, and if ported a DS2 scenario shows the +2 at DEX 4 and none for a ranger.

## Result (user, 2026-12-15)
Keep the port as it is: no two-weapon to-hit change. Recorded in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md); no code change.
