---
type: task
title: 'DS2 journal: side quests'
description: 'The DS2 journal follows the main quest only; add entries for the side quests (Asim''s village G0640001 GF096/GF100/GF101, the mines and others) from the flags their dialogs set.'
status: draft
task_state: done
priority: 7
size: M
depends_on: [/tasks/ds2-journal-relics-ending.md]
touches: [tools/translate/journal.py, tests/scenarios/]
tags: [ds2, journal]
verify: [ds2_journal_side, ds2_journal_end, ds2_journal]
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

## Findings (agent, 2026-12-10)
- **Humbleton** (region 01): `D2HUM1` (quest) opens on bit 64 of `GN042` (`BitCheck`; set when the leader's request is accepted, GPL 50@0x2117 friends / @0x220d pool, and by the dying elder's "Save Humbleton", GPL 49@0x0c06) or any of the three steps. Steps (main): `D2HUMP` GF136 (S241B8D4, the flask filled at the Pool of Heroism, region 36, only writer), `D2HUMR` GF137 (GPL 236@0x0b79 "Another halfling escapes the tunnels", GPL 244@0x06c0), `D2HUMY` GF138 (GPL 245@0x066a, the yuan-ti's prisoners escape). `D2HUM2` (done) GF134: GPL 48@0x0350 in D2RG01.baf, needs GF136+137+138; solves D2HUM1.
- **Iron mines**: `D2MINE1` GN059 = 1 (the foreman, object 74, GPL 77@0x01fb/@0x17d3: only writers of 1; GN059 is his walk state, 3 and 0 later, but the entry fires once). `D2MINE2` (done) GF126: GPL 291 (the foreman's "Submit to a brain peek" greeting, armed by MAS 57 once gflag 605 is set by GPL 272); GPL 78@0x0195 reads GF126 as "you stop the mind flayers". The task's "Boric's treasure @503" was a wrong lead: @503 in the port is "Can you recommend a place to buy goods?".
- **Humbleton's Pool @1025/@1028** (G0310ADF, Cleave) tracks its state in object field 25 only, no flag: covered by D2HUMP instead.
- **Asim's village** (G0640001, GF096/GF100/GF101): not usable. GPL 64 keeps eight gflags as bits of object field 25 and other region-3B talks decode them; with no field 25 in the port every decode test is assumed true, so any talk there sets all eight (G0640001 s0, G0560001 s0...). Follow-up [ds2-journal-asim-village](/tasks/ds2-journal-asim-village.md), after [ds2-field-scratch-bits](/tasks/ds2-field-scratch-bits.md).
- Scenario `ds2_journal_side`.

**Result (2026-12-10):** done. Seven DS2 entries: Humbleton (open, three steps, solved) and the iron mines (open, solved). Scenario `ds2_journal_side` passes 13/13 on this build and fails on main's game (4/13, `--prove`). Asim's village waits on field 25: proposed [ds2-journal-asim-village](/tasks/ds2-journal-asim-village.md).
