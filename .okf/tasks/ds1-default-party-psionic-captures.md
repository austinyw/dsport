---
type: task
title: 'DS1 default party: capture the psionic lists in DOSBox'
description: 'Only K''Ratchek''s Metabolic list was captured. The user takes DOSBox screenshots of every default party member''s psionic lists, then an agent matches the icons and adds the powers to party 6.'
status: draft
task_state: needs-user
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

## Do (agent, after the captures)
Match the icons as the parent task describes (crop the list pane, compare every 16x16 `extract/ds1/img/resource/icon/*.png`, exact RGB over non-zero pixels; powers are `ICON 3000 + id - 139`), and add the ids to party 6's `psionics`.

## Done when
`ds1_default_party` checks every member's captured psionic powers by resref.
