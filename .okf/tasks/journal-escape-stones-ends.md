---
type: task
title: 'Journal: end of the escape, and the standing stones quest'
description: 'Find the flags that end the slave-pen escape and that start/end the visionary''s standing-stones quest, and add journal entries.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/journal-quest-table.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Journal: end of the escape, and the standing stones quest

## Goal
Result (2026-12-06): ESC2 (DS_AREA 1008/1010, the sewer exits) solves ESC1; STN1 (GF655, the visionary's rod) and STN2 (all of GF343..GF348, the six stone hearts) added; scenarios journal_escape (extended) and journal_standing_stones pass. See translator-internals.md, Quest journal.

The "Escape from the Slave Pens" entry (ESC1, GF548) moves to the done section when the party is out of Draj, and the visionary's quest (the hearts of the standing stones) has start and end entries.

## Context
- [Fill the quest journal table](/tasks/journal-quest-table.md) added ESC1 (GF548, Mirlon agrees to escape, G1430349 region 29) and GEM2 (GF512, gem given to Mirlon). No single flag for "escaped" was found: GF498 = 1 ("I'll follow you up past Kurzak") marks the escape under way, not done. Look at what the first area outside the pens sets (area scripts in `work/ds1/src/baf/`), or an area-entered flag; a new flag set from the area script is fine if DS has none.
- Visionary (G1860001, region 0B): "Retrieve the sparkling hearts of the standing stones" and "In ignorance, Teaquetzl's heart was cast down the watery shaft"; both write GF650 = 0. Also GF646 ("You have come! The Shadows of my visions are Flesh"), GF655 (gives a rod "to take you where the stones have life"). The heart retrieval end flag is still unknown.

## Done when
Both quests have start and end entries, and a scenario per quest sees them.

## Depends on
- [Fill the quest journal table](/tasks/journal-quest-table.md)
