---
type: task
title: 'DS1 default party: capture the spell books and psionic lists not yet seen'
description: 'Only Cilla''s mage/cleric level 1 and K''Ratchek''s Metabolic list were captured. Capture the other USE lists (K''Ratchek druid and other disciplines, Cermak''s mage book, every member''s psionic lists) and add them to party 6.'
status: draft
task_state: done
parent: ds1-default-party-powers-spells
priority: 6
size: S
depends_on: []
touches: [gemrb/pregens/parties.txt, tests/scenarios/ds1_default_party.json]
verify: [ds1_default_party]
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

## Decision (user, 2026-12-10)
Option 2: take the save-based rule for the books now. Cermak gets mage 8 9 10 12 (Grease, Magic Missile, Shield, Wall of Fog), and K'Ratchek gets priest 70-80. Psionics wait for the user's DOSBox screenshots, in [ds1-default-party-psionic-captures](/tasks/ds1-default-party-psionic-captures.md).

## Done when
Party 6 gives Cermak mage 8 9 10 12 and K'Ratchek priest 70-80 (each with an SPL), and `ds1_default_party` checks those by resref. Note in `parties.txt` that these two books come from the save rule, not from a capture.

## Needs user (agent, 2026-12-10)
No new DS1 captures exist: `ref/captures/ds1-gog-2026-12-04/` still ends at dsun_027 (017-019 are the only USE shots, per `.okf/reference/ds1-captures.md`), so the icon match cannot run. Tried the other source the parent task named, a save's `CHARSAVE.GFF` (`CHAR` names, `PSIN`, `PSST`, `SPST` dumped with `gff.GFF` + `rdff_entries`):
- `D:\GOG Galaxy\Games\Dark Sun\CHARSAVE.GFF` (shipped, 2020): CHAR 15-19 = Garn, Aticus, Seneca, Deestan, Shandra.
- `D:\GOG Galaxy\Games\Dark Sun\cloud_saves\CHARSAVE.GFF` (2026-10-17): CHAR 1-19 = Shandra, Terranus, Aravinda, Oronis, C'lex'at, Promere, Cenna, Ar'Anda, Railune, Balthbeor, Roxpar, ...
- Neither holds Gerakis, K'Ratchek, Cermak or Cilla, so the default party's books are not in any local save.

Leads from those saves (DS1 `SPST` = one byte per SPIN id, byte n = id n + 1; `PSST` one byte per power, 8 = known):
- Every level-1 preserver there (Oronis, Promere, Terranus 18, Aravinda 14, Ar'Anda 10) has SPST bytes 7 8 9 11 set = mage 8 9 10 12 (Grease, Magic Missile, Shield, Wall of Fog), exactly Cilla's captured book. So DS1 most likely gives every new mage this book, and Cermak (preserver 1) would carry 8 9 10 12.
- Priests there have bytes 69+ set (every priest spell of their castable levels), as Cilla's 70-80: K'Ratchek's druid list is most likely 70-80 too.
- Psionics follow no such rule: the one-discipline characters' PSST is 139 142 143 144 168, a psionicist's 139 142 144 147 162 169 170, but capture 019 shows K'Ratchek's Metabolic list with only Life Draining (147). The default party's powers really need captures.

Questions for the user:
1. Take the DOSBox USE captures listed under "Do" (Start game with an empty party: Cermak MAGE, K'Ratchek CLERIC and each PSIONIC discipline, Gerakis/Cermak/Cilla PSIONIC), or
2. accept the save-based rule for the books now (Cermak mage 8 9 10 12, K'Ratchek priest 70-80) and keep only the psionics waiting for captures?

## Result (agent, 2026-12-11)
Done by the user's option 2: party 6 gives Cermak `spells: [8, 9, 10, 12]` and K'Ratchek `spells: [70..80]` (the SPLs DSSP008-012/070-080 already exist for Cilla), with a `parties.txt` comment that these two books come from the save rule. `ds1_default_party` gets a step checking every member's mage/priest book by resref (Gerakis none, K'Ratchek priest 70-80, Cermak mage 8 9 10 12): PASS 14/14 expects plus the py checks. The psionics were done in ds1-default-party-psionic-captures.
