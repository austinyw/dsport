---
type: task
title: 'DS1 weapon material: the default party''s long sword does 1 less damage'
description: 'DS1 shows Gerakis''s long sword 1.5x1D8+11 next to his club 1.5x1D6+12, and Cilla''s 1D8+6 at STR 19 (+7): a -1 damage the port''s three long sword ITMs (DI01012/13/14, materials 1/3/4) do not have.'
status: draft
task_state: in-progress
parent: ds1-starting-party-vs-captures
priority: 7
size: S
depends_on: []
touches: [tools/items.py, gemrb/pregens/parties.txt, tests/scenarios/ds1_default_party.json]
verify: [ds1_default_party]
tags: [ds1, items, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 weapon material damage

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Captures 009 and 012: Gerakis (STR 24) club 1.5x1D6+12 and long sword 1.5x1D8+11; Cilla (STR 19) long sword 1D8+6, Cermak (STR 19) quarterstaff 1D6+7. So DS1's starting long sword deals 1 less than the STR bonus. DS1 has three long sword base types (items.json 45, 63, 81; materials 3, 4, 1; records DI01013, DI01014, DI01012); the port writes all three as plain 1D8+0, and party 6 carries DI01012 as a guess.

## Do
- Find DSUN.EXE's damage rule per material (bone/obsidian/wood vs metal) and which long sword the default party gets; write the modifier into the ITMs; fix party 6's sword.

## Done when
The port's long sword ITMs carry DS1's material damage and party 6 carries the captured sword.
