---
type: task
title: 'DS2: the starting NPC who talks to the player can be selected and moved like a party member'
description: 'At the start of DS2 the player can control the NPC who is supposed to talk to them: she is not in the party but can be selected and moved.'
status: draft
task_state: open
priority: 2
size: S
depends_on: []
touches: [tools/build_ds2.py, tools/translate/actions.py]
tags: [ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# DS2: the starting NPC who talks to the player can be selected and moved like a party member

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"i can control the starting NPC that is supposed to talk to me. she's not in my party but i can move her around."

## Do
- Identify her (start area, actor name, dialog) with the `gemrb-live` MCP: `load` DS2, list actors, check her EA/allegiance, `InParty`, and whether she is a PC slot or merely selectable (EA PC / CONTROLLED, or `Global`-based joining done early).
- Find which translation step gives her a controllable EA ([ds2-allegiance-ea](/tasks/ds2-allegiance-ea.md) maps DS2 allegiance to EA) and fix it so she is a neutral NPC until the story makes her join, if it does.

## Done when
- A harness scenario at the new-game start: she cannot be selected or ordered, she still starts her conversation with the player, and the party holds only the PC(s). Check DS1's start NPCs for the same.
