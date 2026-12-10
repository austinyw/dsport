---
type: task
title: 'DS1 weapon material: the default party''s long sword does 1 less damage'
description: 'DS1 shows Gerakis''s long sword 1.5x1D8+11 next to his club 1.5x1D6+12, and Cilla''s 1D8+6 at STR 19 (+7): a -1 damage the port''s three long sword ITMs (DI01012/13/14, materials 1/3/4) do not have.'
status: draft
task_state: done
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

## Findings (agent, 2026-12-10)
- DSUN.EXE's rule is already in `items.MATERIAL_DAMAGE` (6868:0489, found for creature-equipment): IT1R material byte 0 wood -2, 1 bone / 2 stone / 3 obsidian -1, metal 4 none. It keys on the exact byte: clubs, quarterstaffs, bows and arrows carry 128 (chatkcha 131, sling 133) and get nothing, which fits the captures (club +12 at STR 24, quarterstaff +7 at STR 19, long sword one less).
- `items.material_damage(bt)` now lowers the ITM damage bonus (not to-hit) and the description's damage line of every DS1 weapon; DS2 (another material table) is unchanged.
- Long swords: DI01012 bone -1, DI01013 obsidian -1, DI01014 metal 0. The captures can't tell bone from obsidian (both -1); party 6 keeps DI01012, which matches the captured damage. Whether DSUN also takes the penalty off to-hit was not checked: follow-up [ds1-material-to-hit](/tasks/ds1-material-to-hit.md).

**Result (agent, 2026-12-10):** DS1 weapon ITMs carry DSUN's material damage penalty (wood -2, bone/stone/obsidian -1; long swords DI01012/13 -1, DI01014 0); party 6 keeps the bone DI01012; `ds1_default_party` checks the wielded damage bonus 0 +2 0 -1.
