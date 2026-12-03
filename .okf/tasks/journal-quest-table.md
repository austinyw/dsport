---
type: task
title: 'Fill the quest journal table'
description: 'Add journal entries for the main DS1 quests and their outcomes to translate/journal.py.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/journal-quest-tracking.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ui, content]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T00:00:00Z
---

# Fill the quest journal table

## Goal
The journal tracks every main DS1 quest: each one gets an entry when it starts and moves to the done section when it ends (an entry with `solves`).

Result (2026-12-02): `journal.ENTRIES` now covers the escape start (GF548), the gem (GF028 hint, GF512 given to Mirlon, solves it) and the Teaquetzl chain (GF650 prophecy, GF278 army, GF631 victory solves both; `solves` accepts a list). Scenarios `journal_escape`, `journal_gem_given`, `journal_teaquetzl`. The allies and the escape/standing-stones ends had no clean flag yet: [alliance quests](/tasks/journal-alliance-quests.md), [escape end and standing stones](/tasks/journal-escape-stones-ends.md).

## Context
- [Journal tracks quests and decisions](/tasks/journal-quest-tracking.md) built the mechanism: `tools/translate/journal.py` `ENTRIES` (flag write → text, section) becomes blocks in the global script BALDUR.baf. It has one entry so far (GF028, Semyon tells where the gem is).
- Find a flag's meaning from the text around its `SetGlobal` in main's `work/ds1/src/dlg/*.d` (dialogs) and `baf/*.baf`. Candidates seen (2026-12-02): GF134 (region 0E, G2150001: "we agree, no more raids"), GF009 ("You have allowed the slave to die"), GF038 (G0070001: "lead the way! After I am healed, the others will follow"), GF005 (Kalkin's agent, Drajian messenger), GF135 (G1830001 "I will help you!"). Each needs its start and end flag, and who the speaker is.
- The gem quest has no end entry yet: find the flag (or item pickup) that marks finding the gem.

## Done when
Each main quest of DS1 has start and end entries, and a scenario per added quest (like `journal_gem`) sees the entry.

## Depends on
- [Journal tracks quests and decisions](/tasks/journal-quest-tracking.md)
