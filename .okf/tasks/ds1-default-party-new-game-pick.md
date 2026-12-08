---
type: task
title: 'DS1 Start game: offer the default party first, as DS1 does'
description: 'DS1 gives a game started with an empty party its default party (Gerakis, K''Ratchek, Cermak, Cilla). The port added it as party 6 of the picker; decide whether it becomes the picker''s first or only choice.'
status: draft
task_state: open
parent: ds1-starting-party-vs-captures
priority: 6
size: S
depends_on: []
touches: [gemrb/GUIScripts/darksun/Start.py, gemrb/pregens/parties.txt, tests/scenarios/start_menu.json, tests/scenarios/pregen_party.json]
tags: [ds1, chargen, fidelity, needs-decision]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 Start game: the default party first

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). DS1's Start game with an empty party (captures 003, 009-016) gives one default party; the port's picker offers five made-up parties (ds1-party-chargen) and now DS1's own as party 6 ("Default Party"). It was appended so the 15 scenarios that start with `"party": 1` keep their party.

## Answer (user, 2026-12-06)
**Open the picker on party 6** (`Start.Party = 6`): DS1's default party is what Start game shows first; the list order and party numbers stay, so no scenario's `party` changes. The made-up parties 1-5 stay selectable.

## Decide (user) (answered above)
- Should Start game open on party 6 (`Start.Party = 6`), list it first (renumber; the scenarios' `party` numbers change), or drop the made-up parties as DS2's port did (one default party)?

## Done when
The picker follows the decision and `start_menu` / `pregen_party` check it.
