---
type: task
title: 'DS2 build: map DS2 status, race, class-bit, allegiance fields and SEARCH criteria'
description: 'core.DS2_FIELD_DS1 maps only DS2 fields whose values match DS1 (id, abilities, name, sex). Status 22, race 41 / 15.41, class bits 15.40, allegiance 23 and SEARCH on field 0 stay untranslatable until their DS2 codes are checked.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [ds2-gpl-field-map.md]
touches: [tools/translate/core.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: map the remaining DS2 field codes

**Opened (agent, 2026-12-03):** follow-up of [ds2-gpl-field-map](/tasks/ds2-gpl-field-map.md); field table in
[DS2 field map](/reference/ds2-field-map.md).

## Goal
DS2 reads of fields whose numbering is known but whose value codes differ from DS1 (or are unchecked) translate
with DS2's codes instead of staying untranslatable.

**Result (2026-12-03):** DS2's race codes, PC class bits and status names are DS1's (shipped roster, DSUN.EXE
strings), so `DS2_FIELD_DS1` maps 15.41/41, 15.40/40 and 22; allegiance 23/77 reads go through
`core.ds2_allegiance_formula` (the IE side SET_ALLEGIANCE writes); SEARCH maps criterion field 0 and range 16-18
(whole inventory). DS2 Stage A TODO lines (base vs branch): `.15.40` 133 -> 17, race 47 -> 0, `.77` 29 -> 0, SEARCH
208 -> 63; the total rose 18200 -> 18244 because translated conditions open bodies that were skipped. Checked:
G0340001 `IF ~Allegiance(Myself,EVILCUTOFF)~` "stay out of here", G0020001 `PartyHasItem("DI30045")` (the flute),
G0350001 `Race(PlayerN,8)`, S02915DC `HPLT("DS4",1)`, G0140001 `LevelInClassGT(PlayerN,0,4)`. Details in
[DS2 field map](/reference/ds2-field-map.md). Left: status `!= 1` (215 lines,
[ds2-status-okay-tests](/tasks/ds2-status-okay-tests.md)), SEARCH range 16-17 and computed SEARCHes
([ds2-search-leftovers](/tasks/ds2-search-leftovers.md)); 17 class-bit lines are assignments or a bare `.15.40`
truth test.

## Do
- Class bits `.15.40` (55 PC reads): DS2's legal-class bits add 0x1, 0x2000, 0x4000, 0x8000 (classes 9-12,
  object-formats 2.4); give `party_class_formula` a DS2 bit table (CLASS_BIT_IDS is DS1's).
- Race `.15.41` / `.41` (26 reads): DS2 race codes (1 human, 8 thri-kreen, 12 monster, 16 mindflayer, 2..7 by
  elimination) vs `rules.RACES`' DS1 codes; map to race.ids.
- Status 22 (34 reads): check DS2's status codes (DSUN.EXE) against DS1's `> 2` = down or dead before mapping to 73.
- Allegiance 23 / 77: DS2 enum (0 party, 7 hostile, ...); `actions.allegiance_ea(a, 'ds2')` already converts writes,
  give `field_formula` the same for reads.
- SEARCH: `core.search_formula` accepts only DS1's criterion field 72; check DS2's SEARCH range meanings
  (DS1: 77-80 inventory, 0-0 the member) before accepting field 0.

## Done when
The DS2 build's TODO counts for these fields drop, checked on one DS2 dialog per mapped field.
