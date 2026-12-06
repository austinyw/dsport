---
type: task
title: 'DS2 spells: port the walls, chain and cloud shapes'
description: 'Wall of Fog, Prismatic Wall, Blade Barrier, Firestorm hit one target or nothing; Chain Lightning does not chain; Incendiary Cloud is one burst.'
status: draft
task_state: done
parent: ds2-spell-effects
priority: 6
size: L
depends_on: [/tasks/ds2-spell-effects.md]
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# DS2 spells: port the walls, chain and cloud shapes

**Opened (agent, 2026-12-05):** follow-up of [ds2-spell-effects](/tasks/ds2-spell-effects.md).

## Goal
DS2's wall, chain and cloud spells act on the area DS2 gives them, not on one target.

## Context
- `tools/spells.py` `DS2_SPELLS`: Wall of Fog 12 has no effect (roster book only; it blocks sight), Prismatic Wall 101 petrifies one target, Blade Barrier 209 and Firestorm 223 damage one target, Chain Lightning 70 hits one target, Incendiary Cloud 94 is one 1d4 burst instead of a 5d2-round cloud.
- DS1's fields (a non-burst template becomes a field, dsun-exe-reference.md "Fields") are the model; the IE way is a lasting area (opcode 98-style or a PRO with a trigger and several explosions), see how GemRB handles `Cloudkill`-style PROs.

## Done when
Each of these six spells acts on its DS2 area (or the shape GemRB can do, written down in creature-spell-sets.md), checked by `spells.py --selftest`.

## Outcome (agent, 2026-12-06)
Result: `DS2_AREA` gives Prismatic Wall 101, Blade Barrier 209 and Firestorm 223 a GemRB wall (`PEF_WALL` box across the caster's facing, one cell thick, the record's area long), Chain Lightning 70 a cone of 40/level (DS2 target 6), and `DS2_LASTING` makes Incendiary Cloud (7 explosions a round apart), Prismatic Wall (10L rounds) and Blade Barrier (3L rounds) re-hit once a round; Wall of Fog stays effect-less (GemRB has no sight-blocking area). `spells.py --selftest` checks shapes, sizes and rounds against the catalogue and five PROs' fields: ok (36 DS1, 57 DS2). Written down in creature-spell-sets.md "DS2 walls, chain and cloud". Follow-ups (proposed): [ds2-area-template-trace](/tasks/ds2-area-template-trace.md), [ds2-wall-of-fog](/tasks/ds2-wall-of-fog.md).
