---
type: task
title: 'Journal entry for the raiders truce (GF134)'
description: 'Find what GF134 means (Balkazar raiders promise no more raids) and add a journal entry if it is a quest step.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/journal-alliance-quests.md]
touches: [tools/translate/journal.py, tests/scenarios/journal_raiders.json]
verify: [journal_raiders, journal_alliance]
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

Result (2026-12-10): done: GF134 = the Mageran raiders stop raiding the caravans; entry RAID "The Raids End" (main section); scenario journal_raiders proven (main FAIL 1/2, branch PASS 2/2).

## Findings (2026-12-10)
GF134 = the Mageran raiders stop raiding the caravans (read from the GPL listings in `extract/ds1/gpl`):
- Set by G2150001 (GPL 215@0x187c) "Of course, we agree. No more raids." after "Stop raiding the caravans!" (offered while gflag 132 = 1 and GF134 = 0), by GPL 215@0x1a81 (with gflag 48), and by GPL 28@0x0292 (region 1A's area handler) when gflag 34 or 45 is set: that is the D1RG1A/D1RG1A01 `SetGlobal("GF134",1)` lines, not a general hostility state.
- Read by the caravan master (GPL 27@0x0c33..0x1a18): with GF134 = 1 only the wyvern riders (GF065) "still trouble my peaceful caravan".
- GPL 62 (Teaquetzl, object 1297) counts GF134, GF268 (Kalinin) and GF065 into lnum[0]: with any, "Your allies are able to divert some of the templar troops", and fewer templars are cloned. The D1RG0A `SetGlobal("GF134",0)` lines are GPL 62@0x0192, a reset of those battle flags that runs only when gflag 269 is set (the battle replays), so a once-only entry on GF134 = 1 never fires at a wrong time.
- Entry `RAID` 'The Raids End' (section main, no quest entry to solve: no flag marks the raiders' quest opening). Scenario `journal_raiders`.
