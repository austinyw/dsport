---
type: task
title: 'DS2: Cursed and Slowed to-hit penalties as the exe has them'
description: 'DS2.EXE''s to-hit function gives a Cursed attacker -1 and a Slowed one -4; the port gives -2 (Heat Exhaustion) and -4 (Bestow Curse) for Cursed and only GemRB''s slow for Slowed.'
status: draft
task_state: proposed
parent: ds2-level2-4-priest-spell-effects
priority: 7
size: S
depends_on: []
touches: [tools/spells.py, tests/scenarios]
tags: [ds2, spells, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# DS2: Cursed and Slowed to-hit penalties as the exe has them

**Opened (agent, 2026-12-17):** found while tracing [ds2-level2-4-priest-spell-effects](/tasks/ds2-level2-4-priest-spell-effects.md).
DS2 DSUN.EXE's to-hit function (file `0x8599E`) reads the attacker's condition bitset: `0x859FF` Cursed (22) -1, `0x85A06` Slowed (91) -4, `0x859F8` Blessed (9) +1. `spells.curse` gives -2 and -4 to hit, from the spell texts, because [ds2-spell-durations-exe](/tasks/ds2-spell-durations-exe.md) had not found the handler.

## Do
- Trace Cursed and Slowed in DS2's saving throw code too (not found yet), then set `spells.curse` and Slow 37 / Improved Slow 76 to what the exe does, or record why the spell text wins.
- A scenario that checks the to-hit and save modifiers.

## Justification
Creatures cast Heat Exhaustion, Bestow Curse and Slow; the penalties decide how often the victims hit.
