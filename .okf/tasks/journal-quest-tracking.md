---
type: task
title: 'Journal tracks quests and decisions'
description: 'Record important decisions and quests in the journal as BG2 does.'
status: draft
task_state: done
priority: 4
size: L
depends_on: []
touches: [tools/translate/, tools/build_game.py, tests/scenarios/, gemrb/GUIScripts/darksun/]
tags: [ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Journal tracks quests and decisions

## Goal
Key DS1 quest flags add journal entries ([idea](/ideas/journal-quests.md)).

Result (2026-12-02): `tools/translate/journal.py` maps flag writes to journal entries; each becomes a block in the global script BALDUR.baf (`AddJournalEntry` once, guarded by a JQ flag), with native GemRB actions and journal UI. First entry: GF028 (Semyon tells where the gem is). Details in [Translator internals](/translation/translator-internals.md); more quests: [Fill the quest journal table](/tasks/journal-quest-table.md). Scenario `journal_gem`.

## Done when
A scenario sees a journal entry after a quest step.

## Depends on
- Nothing: this task can start now.
