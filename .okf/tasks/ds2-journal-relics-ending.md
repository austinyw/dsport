---
type: task
title: 'DS2 journal: relics, the temple and the ending'
description: 'DS2_ENTRIES has the Lord Warrior, Veiled Alliance and Urn quests but nothing marks a relic found, the Temple of the Cosmos or the tarrasque sealed; find the flags (or item checks) and add entries that solve the open quests.'
status: draft
task_state: done
priority: 6
size: M
depends_on: [/tasks/ds2-journal.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ds2, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 journal: relics, the temple and the ending

**Opened (agent, 2026-12-03):** from [ds2-journal](/tasks/ds2-journal.md). See "Quest journal" / "DS2" in [Translator internals](/translation/translator-internals.md).

## Goal
The DS2 journal follows the main quest to its end: each of the four relics (Fire Ruby, Lyre of the Winds, Promere's Hammer, Cup of Life), reaching the Temple of the Cosmos, and the tarrasque sealed in the Urn of Utatci, which solves `D2LW1`, `D2VA1` and `D2URN1`.

## Context
- The relics are items, so no GF flag marks them; GF216 is set when Wren (G084006F/S084F64F, region 38) identifies Promere's Hammer, but by many states. `journal.blocks` only watches a `Global`; a relic entry may need a `PartyHasItem` condition (extend the entry form with an optional trigger).
- G1270001 (the temple's spirit, @7575-@7586) sets no GF flag; it reads GF074. The ending likely lives in GPL the translator leaves as TODO (see the `// Untranslated GPL` headers) or in area scripts (`work/ds2/src/baf`).
- Side quests (e.g. Asim's village G0640001 GF096/GF100/GF101, the mines) can follow once the main chain is complete.

## Done when
A scenario sets the end flag (or gives the relic) and the journal shows the entry, with the earlier quests in the done section.

## Outcome (agent, 2026-12-03)
- `journal.py`: an entry may give `trigger` (BAF trigger list) instead of var/value. New DS2 entries: `D2RUBY`/`D2LYRE`/`D2HAMR`/`D2CUP` (`PartyHasItem` DI30001/DI30003/DI30000/DI30002, section main); `D2TMP1` (DS_AREA = 1068, the Temple of the Cosmos D2RG44, quest); `D2END1` (the Lord Warrior's death var `SPRITE_IS_DEADDS3` while in the temple, done; solves D2LW1, D2VA1, D2URN1, D2TMP1).
- No flag marks the urn sealed: the statues' USE handlers (D2RG44/45 CREATE_USE_TRIGGER objects 2975/2976) are untranslated. Follow-up [ds2-temple-statues](/tasks/ds2-temple-statues.md).
- Scenario `ds2_journal_end` PASS 16/16 (176 s: the first load of D2RG44 takes about 100 s); `ds2_journal` still PASS.
- Side quests not added: follow-up [ds2-journal-side-quests](/tasks/ds2-journal-side-quests.md).
