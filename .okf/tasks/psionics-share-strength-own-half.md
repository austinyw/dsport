---
type: task
title: 'Psionics: Share Strength''s Borrowed half as its own SPL, and targets outside the party'
description: 'A Share Strength drop ends every DSPS158 effect on its target (its own Lent half too, if it shares Strength as well) and cannot reach a target outside the party; a separate SPL for the Borrowed half would fix the first.'
status: draft
task_state: proposed
parent: psionics-share-strength-drop
priority: 8
size: S
touches: [tools/spells.py, gemrb/GUIScripts/darksun/DSPsionics.py]
tags: [psionics, rules]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T09:00:00Z
---

# Psionics: Share Strength's Borrowed half on its own

**Opened (agent, 2026-12-12):** follow-up of [psionics-share-strength-drop](/tasks/psionics-share-strength-drop.md).

## Why
`DSPsionics._drop_share` ends the target's half with `GemRB.RemoveEffects(target, "DSPS158")`, which removes every effect from that SPL. Two limits remain ([psionics](/gameplay/psionics.md) "Port pool", Maintenance):
- A target that also shares Strength (two psionicists sharing with each other) loses its own Lent half (−6) too, while its upkeep goes on charging until `_up` sees nothing left.
- A target outside the party (a summoned or charmed ally) is never found: GUIScript lists only party members, and no GUIScript call returns an effect's caster. Its +3 lasts the SPL's hour.

Justification: both are rare (DS1 says "to an ally", and a party rarely has two sharers), so this is low priority; the first is a cheap build change.

## Do
- In `tools/spells.py`, give the target half its own resource (e.g. DSPS158B, applied to the target by opcode 146/326 from DSPS158) and remove that resref on the target in `_drop_share`; count halves by it in `_halves`.
- Non-party targets: only if an engine-free way is found (e.g. a GUIScript call that lists area actors in the shipped GemRB); otherwise record the limit and close.

## Done when
`psionics_share_strength_drop` still passes, and a scenario with two sharers sees each drop end only its own target's +3.
