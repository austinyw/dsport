---
type: task
title: 'DS1 default party: capture the psionic lists in DOSBox'
description: 'Only K''Ratchek''s Metabolic list was captured. The user takes DOSBox screenshots of every default party member''s psionic lists, then an agent matches the icons and adds the powers to party 6.'
status: draft
task_state: done
verify: [ds1_default_party, pregen_party]
parent: ds1-default-party-uncaptured-books
priority: 6
size: S
depends_on: []
touches: [gemrb/pregens/parties.txt, tests/scenarios/ds1_default_party.json]
tags: [ds1, chargen, fidelity, needs-capture]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T23:30:00Z
---

# DS1 default party: capture the psionic lists

Split from [ds1-default-party-uncaptured-books](/tasks/ds1-default-party-uncaptured-books.md) (user, 2026-12-10): the books use the save-based rule, the psionics wait for captures, since the saves show no rule for them.

## For the user
In DOSBox: Start game with an empty party, USE, pick each member and step through every PSIONIC discipline: K'Ratchek (each discipline besides Metabolic), Gerakis, Cermak, Cilla. Save the screenshots under `ref/captures/` and list them in `.okf/reference/ds1-captures.md`, then set this task `open`.

## Captures (user, 2026-12-11)
`ref/captures/ds1-gog-2026-12-11/` (listed in [ds1-captures](/reference/ds1-captures.md)): 029 Gerakis Kinetics (4 icons), 030 Gerakis Telepath (1), 031 K'Ratchek Kinetics (3), 032 K'Ratchek Metabolic (1), 033 K'Ratchek Telepath (3), 034 Cermak Metabolic (4), 035 Cermak Telepath (1), 036 Cilla Telepath (5). Not captured: Gerakis Metabolic, Cermak Kinetics, Cilla Kinetics and Metabolic (they have no powers there: the USE screen's discipline button skips a discipline with no powers; user, 2026-12-11).

## Do (agent, after the captures)
Match the icons as the parent task describes (crop the list pane, compare every 16x16 `extract/ds1/img/resource/icon/*.png`, exact RGB over non-zero pixels; powers are `ICON 3000 + id - 139`), and add the ids to party 6's `psionics`.

## Done when
`ds1_default_party` checks every member's captured psionic powers by resref.

## Result (agent, 2026-12-11)
Every list slot of 029-036 matched exactly one power icon (ICON 3000-3033 slid over the USE pane, 19 px apart at y 52; exact match failed: DOSBox shows each channel 1 off, 117/93/69 for 116/92/68, so the compare is at 6 bits, `v >> 2`). Counts agree with the task: Gerakis 139 142 143 144 | 169; K'Ratchek 139 142 144 | 147 | 162 169 170; Cermak 147 150 155 156 | 169; Cilla 162 164 166 169 170. Added to party 6's `psionics` (by name) in `gemrb/pregens/parties.txt`; `ds1_default_party` now checks all four members' known powers (DSPSnnn) exactly.
