---
type: task
title: 'DS1 default party: capture the spell books and psionic lists not yet seen'
description: 'Only Cilla''s mage/cleric level 1 and K''Ratchek''s Metabolic list were captured. Capture the other USE lists (K''Ratchek druid and other disciplines, Cermak''s mage book, every member''s psionic lists) and add them to party 6.'
status: draft
task_state: proposed
parent: ds1-default-party-powers-spells
priority: 6
size: S
depends_on: []
touches: [gemrb/pregens/parties.txt, tests/scenarios/ds1_default_party.json]
tags: [ds1, chargen, fidelity, needs-capture]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T00:00:00Z
---

# DS1 default party: the uncaptured books and powers

**Opened (agent, 2026-12-10):** follow-up of [ds1-default-party-powers-spells](/tasks/ds1-default-party-powers-spells.md), which matched the USE captures 017-019 to RESOURCE.GFF icons (spells `ICON 21000 + SPIN id - 1`, powers `3000 + id - 139`). Not captured, so party 6 has none of them:
- K'Ratchek (fighter/druid/psionicist): her cleric (druid) level-1 list, and her psionic lists other than Metabolic (a psionicist shows several disciplines).
- Cermak (preserver 1): his mage level-1 list.
- Gerakis, Cermak, Cilla: their psionic lists (each shows PSI points 39 31 37, so each may hold a wild talent).

## Do
- The user takes DOSBox captures of the USE screen for each list (Start game with an empty party, USE, pick the member, step through MAGE/CLERIC and each PSIONIC discipline). An agent cannot drive DOSBox here.
- Match the icons with the same pixel compare (crop the list pane of a capture, compare every 16x16 `extract/ds1/img/resource/icon/*.png`, exact RGB over non-zero pixels) and add the ids to party 6's `spells` / `psionics`; any spell without an SPL gets one in `spells.SPELLS` (+ `HIT_FX` from DSUN.EXE).

## Done when
`ds1_default_party` checks every member's captured spells and powers by resref.
