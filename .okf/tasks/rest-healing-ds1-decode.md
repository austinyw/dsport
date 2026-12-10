---
type: task
title: 'Rest healing: decode what a DS1 rest heals, then let the user pick the port''s rest healing'
description: 'The port rests only at fire rings and inns but still heals the party to full (GemRB RestParty). DS1 casts the party''s cure spells on rest; whether it also heals HP on its own is not decoded. Decode the DSUN.EXE rest handler and put the choice to the user.'
status: draft
task_state: proposed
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
