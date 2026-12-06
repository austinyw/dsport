---
type: task
title: 'DS2 Fire Shield: port the melee return (attackers take their damage again as fire)'
description: 'DS2.EXE (file 0x5D1D1) hits a melee attacker of a Fire Shielded target with the same damage as fire; the port only halves fire and cold.'
status: draft
task_state: proposed
parent: ds2-spell-durations-exe
priority: 8
size: M
depends_on: [/tasks/ds2-spell-durations-exe.md]
touches: [tools/spells.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS2 Fire Shield's melee return

**Opened (agent, 2026-12-06):** follow-up of [ds2-spell-durations-exe](/tasks/ds2-spell-durations-exe.md).

## Context
- DS2.EXE file `0x5D1D1..0x5D1F4`: after a hit of kind 1 (`[bp+0x16]`) the damage loop checks the target for condition 38 Fire Shielded (ovr24 stub `0x20`) and runs again at the attacker with the damage left, as fire (`0x202`). DS2's own fire/cold halving was not found (only this one `push 0x26` before a far call to ovr24).
- GemRB: BG2's Fire Shield uses opcode 232 (cast a spell when hit) with fixed damage; returning the exact damage dealt has no opcode. Pick the nearest (e.g. op 232 on melee hits with a damage spell sized like the attacker's weapon), and decide whether DS1's halving stays for DS2.

## Done when
`DS2_SPELLS[43]` returns melee damage to the attacker in GemRB (a DS2 scenario shows an attacker hurt by hitting a Fire Shielded caster), or the gap is written down with why.
