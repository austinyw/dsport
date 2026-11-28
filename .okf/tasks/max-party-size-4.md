---
type: task
title: 'Party size 4'
description: 'Dark Sun has at most 4 party members: set the maximum party size to 4 in the game config and check that the GUI and scripts agree.'
status: draft
task_state: done
priority: 1
size: S
depends_on: []
touches: [tools/build_game.py, tests/scenarios/party_size.json]
tags: [config, party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-27T16:30:00Z
---

# Party size 4

## Goal
The party can never hold more than 4 characters, as in Dark Sun.

Result (2026-11-27): `MaxPartySize=4` in both cfgs; scenario `party_size` checks the cfg value and GameCheck.MAX_PARTY_SIZE (a wrong value fails it); full suite 43/43. No DS1 script calls JoinParty, so the full-party join scenario was not possible; GemRB would open the BG PartyReform window (noted in [Port decisions](/decisions/port-decisions.md)).

## Context
- `tools/build_game.py` `write_cfgs()` writes the cfg. GemRB reads the maximum party size from its config (`MaxPartySize`; check the exact key in https://gemrb.org/Manpage.html and the GemRB.cfg sample, and whether the game type's `gemrb.ini` also limits it).
- Check that join dialogs (an NPC joining a full party), the portrait column and character creation all respect 4.

## Approach
1. Add the key; confirm it took effect (run.log, or a GemRB Python query at start).
2. Add a scenario: a party of 4 meets a joinable NPC, and the join is refused or handled the Dark Sun way.

## Done when
The cfg sets 4, the new scenario passes, and the full suite passes.

## Depends on
- Nothing.
