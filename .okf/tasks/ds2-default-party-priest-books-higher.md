---
type: task
title: "DS2 default party: Terrannus's level 2-4 priest books and Thy'rokh's druid book"
description: "Only Terrannus's level-1 priest page is captured (dsun_016). Capture DS2's USE screen at his spell levels 2-4 and Thy'rokh's druid pages, then give both the books DS2 shows, adding the DS2 SPLs they need."
status: draft
task_state: done
parent: ds2-default-party-priest-books
priority: 5
size: M
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/spells.py, tests/scenarios]
verify: [ds2_spellbook_icons, ds2_new_game]
tags: [ds2, chargen, fidelity, needs-capture]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 default party: the higher priest books and the druid's

**Opened (agent, 2026-12-11):** follow-up of [ds2-default-party-priest-books](/tasks/ds2-default-party-priest-books.md).

DS2 stores no priest book: in the shipped CHARSAVE.GFF, the SPST of cleric Terrannus (CHAR 41) and of druid Thy'rokh (CHAR 42) is all 0 (`pregens.ds2_roster`), but capture dsun_016 still shows Terrannus with all 12 level-1 priest spells. So DS2 seems to derive a priest's book from rules, probably every spell of each level the priest can cast. Only the level-1 page is captured, though. Terrannus is cleric 7, so 2e gives him spell levels 1-4. Thy'rokh is druid 6, and 2e druids draw from other spheres than clerics (no Bless, for example).

## Do
- The user captures DS2's USE screen (DOSBox) for Terrannus at "SELECT SPELL LEVEL" 2, 3 and 4, and for Thy'rokh at every level she has. Then match the icons to ICON `21000 + id - 1`, as ds2-spellbook-icons did.
- Add the DS2 SPLs that are missing (`spells.DS2_SPELLS`, plus `DS2_PARTY_BOOK` for the selftest), and give both members the `spells` the captures show.
- Extend `ds2_spellbook_icons` (or `ds2_new_game`) to check the new pages.

## Justification
The first DS2 party's priests should know the spells DS2 gives them. Today the port's Terrannus has no level 2-4 spells and Thy'rokh has no book at all.

## Needs user (agent, 2026-12-12)
Blocked on captures only the user can take. Checked `ref/captures/`: the DS2 set `ds2-gog-2026-12-04` has dsun_000-022, and only dsun_016 is a USE page (Terrannus, level 1); dsun_017 onward are later game screens (dsun_017: the 10000 XP award). No level 2-4 or druid page exists, and the port cannot derive them (DS2 stores no priest book; the rule DS2 uses to fill it is what the captures must show).

What to capture (DOSBox, GOG DS2, the same way as dsun_016): start a new game with the default party, open USE for Terrannus, and screenshot "SELECT SPELL LEVEL" 2, 3 and 4 (one capture each, plus a second page per level if the list scrolls). Then the same for Thy'rokh at every level the screen offers (druid 6: expect 1-3). Drop them in a new folder `ref/captures/ds2-gog-<date>/`, set this task back to `open`, and the next session matches the icons to ICON `21000 + id - 1`.

## Captures so far (user, 2026-12-12)
`ref/captures/ds2-gog-2026-12-12/` (copied from `E:\Games\Dark Sun 2\capture\`): Terrannus, USE, "CLERIC LEVEL n" with the default party at the start: dsun_023 level 1 (12 icons, as dsun_016), dsun_024 level 2, dsun_025 level 3, dsun_026 level 4; each fits on one page (no scroll arrow). Still missing: Thy'rokh's druid book (every level offered). Set `open` once those are in the same folder.
- Thy'rokh (user, 2026-12-12, taken after the opening battle): dsun_027 level 1 (the same 12 icons as Terrannus), dsun_028 level 2, dsun_029 level 3, dsun_030 level 4. The screen labels her book "CLERIC", but she is a (fire) druid (user, 2026-12-12): DS2 shows "CLERIC" for every priest book, a label oversight in the game; do not copy that label, treat her book as a druid's.
- **She levelled up in that battle**: max HP 72 in the new-game capture dsun_016 (`ds2-gog-2026-12-04`, portrait 3 = 47/72; CHARSAVE combat block HP 72) and 77 in dsun_027-030 (42/77); no other party member's max changed (48, 64, 165), so Terrannus's pages are his starting book. Her level-4 page may come only from that level-up (2e priests get 4th-level spells at level 7): give the new-game book levels 1-3 unless DS2's rule (book = every spell of each level the priest can cast) explains level 4 at her starting level; if the port's level-up refills the book by the same rule, the level-4 spells arrive with the level.
- **Start of game, before the opening battle** (user timed it, 2026-12-12; max HP 72/72): dsun_031/032 VIEW CHARACTER (fighter/druid, levels 6/6, EXP 32000, next 35000), dsun_033 level 1, dsun_034 level 2, dsun_035 level 3; **no level-4 page at the start** (user). Pages 1-3 look the same as the post-battle dsun_027-029. So the new-game book is levels 1-3; the level-4 page (dsun_030) comes with the druid level she gains at 35000 XP in that battle (druid 7).

## Result (agent, 2026-12-12)
Every icon of `ref/captures/ds2-gog-2026-12-12` dsun_023-035 was searched for DS2 RESOURCE.GFF ICON 21000-21268 (`extract/ds2/img/resource/icon`, opaque pixels within 8 per channel, as ds2-spellbook-icons); a slot matching two ICONs (same picture: 21041/21124, 21030/21136, 21026/21150, 21122/21182) takes the one of the page's level. Slot counts checked by eye on dsun_024-026 and 034.
- Terrannus (new game): L1 dsun_023 = 116-127; L2 dsun_024 = 128 129 130 132 133 134 136 137 138 141 142 (11); L3 dsun_025 = 145 147-151 153-156 158-165 (18); L4 dsun_026 = 170 174 187 189.
- Thy'rokh (new game, dsun_033-035; post-battle dsun_027-029 identical): L1 = 116-121 123-127 (11: **no Magical Stone 122**, so dsun_027 is not "the same 12 icons"); L2 = 128 129 130 132 134-142 (13); L3 = 146-160 162 164 165 (18). Her post-level-up L4 dsun_030 = 166 168 169 171 172 175 176 178-183 185 186 (15), left to follow-up ds2-priest-book-levelup.
- So DS2's priest book is not every spell of a level: the two books differ by element (his Dustdevil, Stone Shape, Return to Earth, Condense; her Flame Blade, Resist Fire/Cold, Create Smoke).
- `parties_ds2.txt`: Terrannus 45 spells, Thy'rokh 42. `spells.DS2_SPELLS` gains 34 priest spells (128-165, 170, 174, 187 as needed), `DS2_PARTY_BOOK` the union of both books, `DS2_EFF` their condition codes, `DS2_RANGE_PER_LEVEL` 146 and 160 (120, RESOURCE.GFF), `DS2_SELF` the target-7 ones. Effects: DS1 namesakes (137 Hold Person, 147-150 Cure/Cause Blindness/Disease), plain opcodes (130, 132, 139, 140, 146, 157, 170), the rest `NONE` (follow-up ds2-level2-4-priest-spell-effects). `spells.py --selftest`: ok (52 DS1, 99 DS2).
- `ds2_spellbook_icons` now also shows Terrannus's levels 2-4 through the window's level buttons and checks each page's ids and icons, and checks Thy'rokh's levels 1-4 (nothing at 4).
