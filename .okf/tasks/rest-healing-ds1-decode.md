---
type: task
title: 'Rest healing: decode what a DS1 rest heals, then let the user pick the port''s rest healing'
description: 'The port rests only at fire rings and inns but still heals the party to full (GemRB RestParty). DS1 casts the party''s cure spells on rest; whether it also heals HP on its own is not decoded. Decode the DSUN.EXE rest handler and put the choice to the user.'
status: draft
task_state: done
verify: [rest_fire_ring, rest_fire_ring_1310]
parent: rules-lethality-pass
priority: 5
size: M
touches: [tools/bafbuild.py, gemrb/override, tests/scenarios]
tags: [rules, rest, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Rest healing: decode what a DS1 rest heals, then let the user pick the port's rest healing

**Opened (agent, 2026-12-10)** from [rules-lethality-pass](/tasks/rules-lethality-pass.md): of the knobs checked there, the rest's full heal is the one place where the port is still softer than DS1 and has no task. [rest-fire-rings-healing](/tasks/rest-fire-rings-healing.md) moved resting to fire rings and inns but left GemRB's full heal "until the user decides" and noted that the rest handler is not decoded.

**Why:** the user's rule is "at least as deadly as DS1" ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), "Lethality check"). A full heal on every fire ring rest makes long dungeons easier than in DS1 if DS1 heals only through cure spells.

## Do
- Find the DSUN.EXE rest handler (the fire ring objects 1307/1310 call it; opends `docs/reference/combat-flow.md` and the DS1 disassembly notes first): what HP a rest restores apart from the auto-cast cure spells (M p5).
- Put the choice to the user (needs-user): DS1's healing (cure spells auto-cast plus whatever was decoded), or keep the full heal. GemRB's knobs: `RestParty` hp argument, `splspec.2da` flag 16 (cast healing spells on rest).
- After the decision: build it, scenario that rests at a fire ring with a wounded party and checks the HP after.

## Done when
The decoded rule is in the Resting row of the concept, the user's choice is recorded, and the port's rest heals that way (scenario).

## Result (2026-12-10)
DS1's rest heals HP to full, the same as the port's GemRB `RestParty()`, so there is nothing left for the user to choose and no build change.
- Decode (`ndisasm -b16 -e 0x8066d -o 0x8066d "games/Dark Sun/DSUN.EXE"`): per party member, if status is 2 or 3 (or the caller passes 1) the status becomes 1 (well). Then, for every member with status 1, at 0x86e-0x8af current HP (record `[0x1665]+id*0x3a`, +0) = base record (`[0x1661]+[rec+4]*0x47`) +0x8, and at 0x8c4-0x8f3 PSPs (+2) = base +0xc. Drained STR (+0x22) goes back to base +0x1b. Base +0x8 is the maximum: yuan-ti `GameWorld.Rest` (`GameWorld.Items.cs:737-740`) does `if (v.Status == Vitals.Well) v.Hp = v.MaxHp;`, and opends chargen-flow section 4 says "heals hp/psp to base".
- The cures (cleric/druid 5+, druid 7+ for poison) and a 1000-damage hit on a member poisoned when the rest starts are the rest's other parts. The port does neither, so they are filed as the proposed task [ds1-rest-cures-poison](/tasks/ds1-rest-cures-poison.md).
- User choice: none needed. The task asked for one only if DS1 healed less than full. Keeping the full heal is DS1's way ([Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md), Resting rows updated).
- Scenario: `rest_fire_ring` and `rest_fire_ring_1310` already rest a party member at 1 HP at a fire ring and assert HP == max HP afterwards. `rest_fire_ring`'s note now gives the DS1 rule instead of "the user has not chosen".
