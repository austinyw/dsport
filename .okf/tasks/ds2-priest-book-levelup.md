---
type: task
title: 'DS2: a priest gains the next spell level''s book at a level-up'
description: 'DS2 fills a priest''s book by rule (no SPST). Thy''rokh''s level-4 page (dsun_030) appears with druid 7 after the opening battle; the port gives her no level-4 spells at that level-up.'
status: draft
task_state: proposed
parent: ds2-default-party-priest-books-higher
priority: 6
size: M
depends_on: [/tasks/ds2-level2-4-priest-spell-effects.md]
touches: [gemrb/GUIScripts/darksun, tools/spells.py, tests/scenarios]
tags: [ds2, levelup, spells, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2: a priest gains the next spell level's book at a level-up

**Opened (agent, 2026-12-12):** follow-up of [ds2-default-party-priest-books-higher](/tasks/ds2-default-party-priest-books-higher.md).

DS2 stores no priest book; its USE screen shows a book per element. The new-game captures `ref/captures/ds2-gog-2026-12-12/dsun_033-035` give druid Thy'rokh levels 1-3 and no level-4 page; after the opening battle (druid 7 at 35000 XP, max HP 72 -> 77) `dsun_030` shows a level-4 page of 15 spells: DS2 SPIN 166, 168, 169, 171, 172, 175, 176, 178, 179, 180, 181, 182, 183, 185, 186 (icons ICON 21000 + id - 1, matched pixel for pixel; slot 13 also matches ICON 21122, the same picture). The port's level-up (DSLevelUp, Training box) offers picks instead and does not add that page. 11 of those 15 ids are not in `spells.DS2_SPELLS` yet.

## Do
- Find the rule DS2 uses (DS2.EXE: the element or sphere table behind each priest book; Terrannus's earth book and Thy'rokh's fire book differ, she lacks Magical Stone 122 and has Flame Blade 135) so any priest gets the right page, not only Thy'rokh.
- At a DS2 priest's level-up that opens a spell level, learn that level's page (DS2_SPELLS gains the missing SPLs).
- A scenario: level Thy'rokh to druid 7 and check her level-4 page equals dsun_030.

## Justification
Without it the party's druid never gains 4th-level spells in the port, while DS2 gives them after the first fight.
