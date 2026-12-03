---
type: task
title: 'DS2 journal: side quests'
description: 'The DS2 journal follows the main quest only; add entries for the side quests (Asim''s village G0640001 GF096/GF100/GF101, the mines and others) from the flags their dialogs set.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/ds2-journal-relics-ending.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ds2, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 journal: side quests

**Opened (agent, 2026-12-03):** from [ds2-journal-relics-ending](/tasks/ds2-journal-relics-ending.md). See "Quest journal" / "DS2" in [Translator internals](/translation/translator-internals.md).

## Goal
`journal.DS2_ENTRIES` gets an open and a solved entry for each DS2 side quest with a clear flag: Asim's village (G0640001, GF096/GF100/GF101), the mines (Boric's treasure, @503), Humbleton's Pool of Heroism (G0310ADF @1025/@1028) and others.

## Context
- Many DS2 states set several flags at once: confirm a flag is written by one speaker only, and read the SAY text around the SetGlobal, before using it.
- An entry may give `trigger` (a list of BAF triggers) instead of var/value, e.g. `PartyHasItem` for a quest item.

## Done when
A scenario sets each side quest's flags and the journal shows the entries, the solved ones in the done section.
