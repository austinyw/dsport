---
type: task
title: "DS2 default party: give Terrannus (and Thy'rokh) their priest books"
description: "DS2's capture dsun_016 shows Terrannus knowing all 12 level-1 priest spells (SPIN 116-127), but the port's Terrannus knows none and DS2_SPELLS has SPLs for only 4 of them. Add the missing DS2 SPLs and the priest books to parties_ds2.txt."
status: draft
task_state: done
parent: ds2-spellbook-icons
priority: 5
size: M
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/spells.py, tools/pregens.py, tests/scenarios]
tags: [ds2, chargen, fidelity]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS2 default party: the priest books

**Opened (agent, 2026-12-11):** follow-up of [ds2-spellbook-icons](/tasks/ds2-spellbook-icons.md).

The USE capture `ref/captures/ds2-gog-2026-12-04/dsun_016.png` shows the DS2 default party's cleric Terrannus with 12 level-1 priest spells. They match ICON 21115-21126 pixel for pixel, which is DS2 SPIN 116-127: every level-1 priest spell. In the port, `B.Known(Terrannus, priest, 0)` is empty: `parties_ds2.txt` gives `spells` only to preservers (from the SPST wizard bits). Also, `spells.DS2_SPELLS` has no entry for 117, 118, 121, 123, 124, 125, 126 or 127, so `pregens.py` would refuse those ids.

## Do
- Add DS2 SPLs for the 8 missing level-1 priest spells. Reuse DS1's `spells.SPELLS` entries of the same name where they exist (ds1-default-party-powers-spells added several).
- Give Terrannus `spells: [116 .. 127]`. Find out whether DS2 clerics know every spell of the levels they can cast (Terrannus is level 7, so up to level 4): from a save's SPST or another capture. Thy'rokh (druid 6) is not captured.
- In `ds2_spellbook_icons`, drop the LearnSpell step and check that the book holds all 12.

## Justification
DS2's default cleric starts with an empty priest book, though the original shows a full level-1 list. That is a visible fidelity gap in the first DS2 party.
verify: [ds2_spellbook_icons, ds2_new_game]
**Result (2026-12-11):** DS2_SPELLS gains the 8 missing level-1 priest spells (117 Curse, 118 Cure Light Wounds, 121 Invisibility to Undead, 123 Protection from Evil, 124 Remove Fear, 125 Cause Fear, 126 Sanctuary, 127 Shillelagh). Their ranges match RESOURCE.GFF (180, -2, -2, -2, 30, 30, -2, -1), and their effect codes (22 54 75 -35 35 87) are in DS2_EFF. Effects are DS1's spell of the same name. A new selftest checks they equal SPELLS 71-80 at levels 1-9. Sanctuary is DS2-only and uses opcode 153 for 2+L rounds. 121, 123 and 127 do nothing, as in DS1. `spells.py --selftest`: ok (52 DS1, 65 DS2). Terrannus gets `spells: [116..127]`. On the open question: CHARSAVE.GFF stores no priest book. The SPST of Terrannus (CHAR 41) and Thy'rokh (CHAR 42) is empty, while Meggyn and Ar'Anda hold their wizard bits. So DS2 builds a priest's book from rules, but only the level-1 page is captured. His level 2-4 books and Thy'rokh's druid book wait for captures in proposed ds2-default-party-priest-books-higher. In `ds2_spellbook_icons`, the LearnSpell step is gone, and the scenario now asserts that the book is exactly DSSP116-127 and that the icons are exactly 21115-21126. Its run log shows all 12 known and icons 21115-21126 in order. `session.py gate --build`: DS1 and DS2 receipts, DS2 13/13 PASS (ds2_spellbook_icons, ds2_new_game included), finish precheck passed.
