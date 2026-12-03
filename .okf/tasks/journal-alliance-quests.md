---
type: task
title: 'Journal entries for the alliance quests'
description: 'Add start and end journal entries for each village or tribe that joins the alliance against Draj.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/journal-quest-table.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Journal entries for the alliance quests

## Goal
Each ally the party recruits against Draj gets a journal entry when its leader is asked and another when it joins (or refuses for good).

## Context
- [Fill the quest journal table](/tasks/journal-quest-table.md) added the Teaquetzl chain (GF650 prophecy, GF278 army marches, GF631 victory) to `tools/translate/journal.py` `ENTRIES`; `solves` takes a key or a list.
- Candidate "joins the alliance" flags found 2026-12-02 (check the text around each `SetGlobal`; a scratch scanner that prints each GF write with the SAY/REPLY before it is quick to rewrite from the tra and `.d` files):
  - GF136, G0390001 (region 1F): "In that case, we gladly agree to your alliance!"
  - GF719, G20809E0 (region 08): "Yes, we'll gladly join your alliance. We must go to a village and hide what remains of our wagons"
  - GF629, S184E627 / G1750001: "Gedron, too, has sent warriors" / "A messenger from Gedron pledged to support us"
  - GF178, S184E627 (0B): "We feared many would have to fight with only pitchforks and shovels" (weapons delivered?)
  - Cedrilte: tra @5347 "Word came from Cedrilte that they will join the alliance"; @3221 (a chief who wants the bandits gone first); GF134 (region 0E, G2150001 "we agree, no more raids").
  - GF186, G0430001 (1F) warrior chief keen on war with Draj.
- GF005 is a scratch flag used by many unrelated dialogs: never a quest flag.

## Done when
Each ally has its entries and a scenario (like `journal_teaquetzl`: set the flag, wait for `JQ<key>`, check the section) sees them.

## Depends on
- [Fill the quest journal table](/tasks/journal-quest-table.md)
