---
type: task
title: 'Journal entry for the raiders truce (GF134)'
description: 'Find what GF134 means (Balkazar raiders promise no more raids) and add a journal entry if it is a quest step.'
status: draft
task_state: open
priority: 6
size: S
depends_on: [/tasks/journal-alliance-quests.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Journal entry for the raiders truce (GF134)

## Goal
If GF134 marks the raiders' promise to stop raiding (and so a step toward Cedrilte joining the alliance), the journal records it.

## Context
- G2150001 (region 0E, raiders who serve Balkazar) sets GF134 = 1 at @1572 "Of course, we agree. No more raids. Is that all?"; the next reply @1573 is "You must ally with me against Draj."
- But area scripts set it too: D1RG1A.baf sets GF134 = 1 in about 20 places and D1RG0A.baf resets it to 0. Read those blocks first: if GF134 is a general "raiders hostile/peaceful" state, a journal block on value 1 may fire at the wrong time.
- Chaya of Cedrilte (G0390001) wants the bandits gone before she helps (@3221-@3224); her join flag is GF136 ([journal-alliance-quests](/tasks/journal-alliance-quests.md)).
- Entries live in `tools/translate/journal.py` `ENTRIES`; scenario pattern: `tests/scenarios/journal_alliance.json`.

## Done when
GF134's meaning is written down in the task, and either an entry with a passing scenario exists or the task says why none fits.
