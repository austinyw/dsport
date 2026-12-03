---
type: task
title: 'DS2 journal: quest entries keyed on DS2 flags'
description: 'translate/journal.py ENTRIES are DS1 quests on DS1 global flags, so the DS2 build passes none; write DS2''s from its dialogs.'
status: draft
task_state: done
priority: 5
size: S
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/journal.py, tools/build_ds2.py, tests/scenarios/ds2_journal.json]
tags: [ds2, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 journal

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). `build_game.translate_game(journal_entries=...)` takes the entries; DS1 passes `journal.ENTRIES` (DS1 quests keyed on DS1 `GF<n>` flags), DS2 passes `[]` (`build_ds2.extract`).

**Result (agent, 2026-12-03):** `journal.DS2_ENTRIES` (three quest entries: the Lord Warrior GF332, the Veiled Alliance GF343, the Urn of Utatci GF400), passed by `build_ds2.extract`; scenario `ds2_journal`. Relics, temple and ending: [ds2-journal-relics-ending](/tasks/ds2-journal-relics-ending.md).

## Do
- Find DS2's main quest steps in its dialogs (the flags they set) and write `DS2_ENTRIES` in `journal.py`'s form; pass them in `build_ds2.extract`.
- A scenario: setting a flag adds its entry.
