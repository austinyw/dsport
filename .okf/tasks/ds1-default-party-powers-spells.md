---
type: task
title: 'DS1 default party: identify and teach Cilla''s spells and K''Ratchek''s psionic powers'
description: 'The DS1 USE captures show Cilla 4 mage and 11 cleric level-1 spells and K''Ratchek 1 metabolic power, as icons only; the SEGOBJEX records hold none. Identify them and give them to party 6.'
status: draft
task_state: proposed
parent: ds1-starting-party-vs-captures
priority: 6
size: M
depends_on: []
touches: [gemrb/pregens/parties.txt, tools/pregens.py, tests/scenarios/ds1_default_party.json]
tags: [ds1, chargen, fidelity]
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
