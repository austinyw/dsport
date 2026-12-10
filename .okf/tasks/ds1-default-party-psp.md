---
type: task
title: 'DS1 default party: PSP maximum 39 52 31 37'
description: 'Once the PSP pool exists, give DS1''s default party the captured PSI maxima (parties.txt party 6 `psp`) and check them in ds1_default_party.'
status: draft
task_state: in-progress
parent: ds1-starting-party-vs-captures
priority: 6
size: S
depends_on: [/tasks/psionics-psp-pool.md]
touches: [tools/pregens.py, gemrb/pregens/parties.txt, tests/scenarios/ds1_default_party.json]
tags: [ds1, psionics]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 default party: PSP

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). The captures show PSI 39/39, 52/52, 31/31, 37/37 (Gerakis, K'Ratchek, Cermak, Cilla); party 6 carries them as `psp` (unused). The SEGOBJEX records store 27 52 20 30: DS1 adds a level part to all but K'Ratchek (see [psionics](/gameplay/psionics.md): Gerakis 27 = 7 (CON) + 20 (WIS)). Either take the captured values or derive them with the pool's formula, as [ds2-pregen-psp](/tasks/ds2-pregen-psp.md) does for DS2.

## Done when
`ds1_default_party` checks PSP 39 52 31 37.
