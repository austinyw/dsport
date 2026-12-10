---
type: task
title: 'DS1 default party: identify and teach Cilla''s spells and K''Ratchek''s psionic powers'
description: 'The DS1 USE captures show Cilla 4 mage and 11 cleric level-1 spells and K''Ratchek 1 metabolic power, as icons only; the SEGOBJEX records hold none. Identify them and give them to party 6.'
status: draft
task_state: done
parent: ds1-starting-party-vs-captures
priority: 6
size: M
depends_on: []
touches: [gemrb/pregens/parties.txt, tools/pregens.py, tools/spells.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, chargen, fidelity]
verify: [ds1_default_party]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T00:00:00Z
---

# DS1 default party: spells and psionic powers

**Opened (agent, 2026-12-06):** follow-up of [ds1-starting-party-vs-captures](/tasks/ds1-starting-party-vs-captures.md). Party 6 of `gemrb/pregens/parties.txt` is DS1's default party, but carries no spells and no psionic powers: the SEGOBJEX records 32000-32003 have spell_set and psionic_set 0, and the USE captures (`ref/captures/ds1-gog-2026-12-04/dsun_017-019.png`) show icons only:
- 017 Cilla, MAGE LEVEL 1: 4 icons (orange blob, yellow bars, grey shield, blue frame).
- 018 Cilla, CLERIC LEVEL 1: 11 icons (she is a druid; DS1 may give a priest every level-1 spell of its sphere).
- 019 K'Ratchek, PSIONIC "Metabolic": 1 icon (other disciplines not captured). Every member also shows PSI points (39 52 31 37), so each may have a wild talent.

## Do
- Map the icons to spells/powers: DS1's spell icons in RESOURCE.GFF (or the port's converted SPL icons), or a fresh DOSBox capture with the spell names hovered. Find where DSUN.EXE gives the default party its spells and powers (a save's SPST/PSST after Start game with an empty party: `CHARSAVE.GFF`).
- Write them into party 6 (`spells` takes DS2 ids today: extend it to DS1's) and `psionics`; check them in `ds1_default_party`.

## Done when
`ds1_default_party` checks every captured spell and power by resref.

**Result (2026-12-10):** The capture icons match RESOURCE.GFF ICON chunks pixel for pixel (every non-transparent pixel of a 16x16 icon equal in RGB): spells are `ICON 21000 + SPIN id - 1` (capture 018's 11 icons are 21069-21079 in order, so the offset is fixed), powers `3000 + id - 139` (34 icons for 34 powers). Cilla: mage Grease 8, Magic Missile 9, Shield 10, Wall of Fog 12 (017: 21007 21008 21009 21011); cleric 70-80, every level-1 priest spell (018). K'Ratchek: Life Draining 147 (019: ICON 3008, a psychometabolic science). `parties.txt` party 6 carries them (`spells` now takes DS1 SPIN ids for the DS1 game, priest ids need a cleric/druid; `pregens.build` takes the game); `spells.SPELLS` gains SPLs for the 10 that had none (Grease/Entangle/Bless as DS2's, Shield, Curse, Magical Stone, Remove Fear by 2e; Invisibility to Undead, Protection from Evil, Shillelagh castable stubs) with their DSUN.EXE hit FX (selftest `HIT_FX matches DSUN.EXE` ok). `ds1_default_party` checks the books by resref: PASS 14/14. Not captured, so not given: K'Ratchek's druid book and other disciplines, Cermak's book, the others' psionics (follow-up ds1-default-party-uncaptured-books); the three stub effects (ds1-level1-priest-spell-effects).