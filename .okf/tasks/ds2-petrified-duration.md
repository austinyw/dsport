---
type: task
title: 'DS2 spells: does Petrified end with its timer (Prismatic Spray 0 rounds, Prismatic Wall L turns)?'
description: 'DS2.EXE gives Prismatic Spray''s Petrified a 0 duration and Prismatic Wall''s L turns; the port petrifies for good. Trace condition 70''s handler.'
status: draft
task_state: proposed
parent: ds2-spell-durations-exe
priority: 7
size: M
depends_on: [/tasks/ds2-spell-durations-exe.md]
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 Petrified: permanent or timed?

**Opened (agent, 2026-12-06):** follow-up of [ds2-spell-durations-exe](/tasks/ds2-spell-durations-exe.md).

## Context
- `spells.ds2_duration` (DS2.EXE ovr24+0x1E81): Prismatic Spray 91 is 0d1 rounds = 0 (a timer due at once, so it ends with DS2's round); Prismatic Wall 101 is 0d0 + 1/level turns.
- The port gives both condition 70 Petrified as op 134 for good (`timing=1`). Whether DS2's Petrified add handler makes the stone permanent (or kills) regardless of the timer is not known: DS2's condition handler table is not found (ovr24+0x16F6 calls ovr24+0x1CB6 per condition; a start).
- See "DS2 durations in DS2.EXE" in `.okf/gameplay/creature-spell-sets.md`.

## Done when
Condition 70's effect and end in DS2.EXE are read and `DS2_SPELLS[91]` / `[101]` follow it (or the permanent port is written down as kept, with why).
