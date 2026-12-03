---
type: task
title: 'DS2: the Temple of the Cosmos statues and the urn sealing'
description: 'The four elemental statues in D2RG44/D2RG45 take the relics through area USE triggers (CREATE_USE_TRIGGER objects 2975/2976) that the translator leaves as TODO; translate them so placing the relics seals the urn, then give the journal a real urn-sealed entry.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/ds2-journal-relics-ending.md]
touches: [tools/translate/bafbuild.py, tools/translate/journal.py, tests/scenarios/]
tags: [ds2, translator, journal]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: the Temple of the Cosmos statues and the urn sealing

**Opened (agent, 2026-12-03):** from [ds2-journal-relics-ending](/tasks/ds2-journal-relics-ending.md). See "Quest journal" / "DS2" in [Translator internals](/translation/translator-internals.md).

## Goal
In the Temple of the Cosmos the party places each relic (Fire Ruby DI30001, Lyre DI30003, Promere's Hammer DI30000, Cup of Life DI30002) on the statue of its sphere (Aravinda, G1270001 @7583), which seals the tarrasque in the Urn of Utatci. That logic is untranslated, so the game cannot be finished as DS2 intends.

## Context
- `todo/todo_rgn44.txt`: `D2RG44.baf: GPL GPL123@0x00e4 / @0x02a9 CREATE_USE_TRIGGER -- object 2975/2976: no GemRB event for this trigger on a area`; the same in `todo_rgn45.txt` (GPL324@0x08d5, GPL325@0x0cbb).
- D2RG4400.baf (GPL124) holds the Lord Warrior battle and `CINEMATIC 3` (REQUEST 6, untranslated); `todo_rgn42.txt` has CINEMATIC 4. Which one is the ending movie is not checked.
- The journal's end entry `D2END1` watches the Lord Warrior's death (SPRITE_IS_DEADDS3 while DS_AREA = 1068) for now; once the statues set a flag, add an urn-sealed entry (or move D2END1 to that flag).

## Done when
A scenario uses the four relics on the statues, the script's sealing flag is set, and the journal shows the urn sealed.
