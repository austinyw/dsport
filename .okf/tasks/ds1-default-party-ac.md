---
type: task
title: 'DS1 default party: AC 8 0 6 4 as the captures show'
description: 'The port gives DS1''s default party AC 10 10 10 10; DS1 shows 8 0 6 4 (Gerakis, K''Ratchek, Cermak, Cilla). Needs the DEX AC table, the thri-kreen''s natural AC 5 and Cilla''s worn piece.'
status: draft
task_state: proposed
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
