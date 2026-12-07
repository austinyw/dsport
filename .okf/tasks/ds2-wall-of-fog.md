---
type: task
title: 'Wall of Fog: a fog that blocks sight (DS1 12, DS2 12)'
description: 'Wall of Fog casts and does nothing in both games: DS fog hides the cells it covers.'
status: draft
task_state: open
parent: ds2-spell-walls
priority: 8
size: M
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# Wall of Fog: a fog that blocks sight

**Opened (agent, 2026-12-06):** follow-up of [ds2-spell-walls](/tasks/ds2-spell-walls.md).

## Answer (user, 2026-12-06)
**Approximate it, no engine change:** creatures inside the wall are invisible (opcode 20-style) for the spell's time, using the 'W' wall PRO from ds2-spell-walls. It does not hide what is behind the wall; write that gap into creature-spell-sets.md.

## Goal
Wall of Fog hides what is behind it, as DS's fog field does, or the port writes down why it cannot.

## Context
- DS1's fog (area template kind 0, flag 0x10) marks its cells with map flag 0x80 and does nothing to those in it (dsun-exe-reference.md "Areas", "Fields"). DS2's catalogue: target 2 (wall), area 80 + 40/level, "instant".
- GemRB has no spell-made area that blocks sight. Options: an engine feature (upstream), or an approximation (opcode 20-style invisibility on those in the wall for its time, using the 'W' wall PRO from ds2-spell-walls). Needs a port decision.

## Done when
Wall of Fog either blocks sight in the port with a checked scenario, or the decision not to is in creature-spell-sets.md.
