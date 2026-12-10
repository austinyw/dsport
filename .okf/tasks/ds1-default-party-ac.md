---
type: task
title: 'DS1 default party: AC 8 0 6 4 as the captures show'
description: 'The port gives DS1''s default party AC 10 10 10 10; DS1 shows 8 0 6 4 (Gerakis, K''Ratchek, Cermak, Cilla). Needs the DEX AC table, the thri-kreen''s natural AC 5 and Cilla''s worn piece.'
status: draft
task_state: done
verify: [ds1_default_party]
parent: ds1-starting-party-vs-captures
priority: 6
size: S
depends_on: [/tasks/dex-ac-table.md]
touches: [gemrb/pregens/parties.txt, tools/pregens.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, chargen, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 default party: AC

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Captures 009-016: AC Gerakis 8, K'Ratchek 0, Cermak 6, Cilla 4. The port (party 6, scenario `ds1_default_party` prints it) gives 10 for all four: no `ac` key, no DEX AC ([dex-ac-table](/tasks/dex-ac-table.md)), no thri-kreen base 5. The SEGOBJEX records 32000-32003 store ac 9 5 6 10.
- K'Ratchek: 5 (thri-kreen) - 5 (DEX 21) = 0 fits AD&D's DEX table.
- Cilla: 10 - 5 (DEX 21) = 5, so her worn piece (inventory capture 012, right column 2nd slot, a brown item) gives -1: identify it and add it to `items`.
- Gerakis: DEX 15 gives no AD&D bonus; 9 in his record and 8 shown: find where the -1/-2 comes from (gladiator AC? see dex-ac-table's DS2 Gerakis question).
- Cermak: DEX 18 (-4) would give 6 from 10: his record 6 may already hold it.

## Done when
`ds1_default_party` asserts AC 8 0 6 4.

## Result (2026-12-10)
`ds1_default_party` asserts AC `[8, 0, 6, 4]` and passes (it read `[9, 0, 6, 4]` before Gerakis's `ac`). DSUN.EXE's combat AC is the character record's base AC (+0x27) plus the equipment walk (ref/opends `docs/reference/combat-flow.md`, `compute_AC`), and the port adds DEX through `dexmod.2da` ([dex-ac-table](/tasks/dex-ac-table.md)). `gemrb/pregens/parties.txt` party 6: Gerakis `ac: 9` (his record's 9, less DEX 15 -1 = 8; no gladiator bonus, that is level 5), K'Ratchek `ac: 5` (record, thri-kreen; less DEX 21 -5 = 0), Cilla wears `DI01022` Chest Armor (DS1 item 6, AC 1, leather; capture 012's chest slot, the second slot of the right column) in CRE slot 1: 10 - 5 - 1 = 4. Cermak keeps 10: 10 less DEX 18 -4 = 6 matches the capture, but his record says 6, so DSUN would show 2 if it added DEX to it; proposed [ds1-pc-record-ac-dex](/tasks/ds1-pc-record-ac-dex.md) to find why.
