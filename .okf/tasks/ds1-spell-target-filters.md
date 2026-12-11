---
type: task
title: 'DS1: the other spell target filters (Hold/Charm Person, Dismissal, Haste/Slow sides)'
description: 'DSUN.EXE 80F5:1CF7 limits more spells than Hold Undead: Hold Person/Charm Person to races 1-7, Charm Person or Mammal also 12, Dismissal/Abjure race 14, Haste the caster side, Slow/Curse/Minor Malison the other side, Bless/Aid caster side with no enemy beside. The port applies them to anyone.'
status: draft
task_state: done
verify: [ds1_hold_person_persons_only, hold_undead_undead_only]
parent: ds1-hold-undead-only
priority: 4
size: M
touches: [tools/spells.py, tools/actors.py]
tags: [rules, spells]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T00:00:00Z
---

# DS1: the other spell target filters

## Context
[ds1-hold-undead-only](/tasks/ds1-hold-undead-only.md) ported the undead filter of DSUN.EXE `80F5:1CF7` (yuan-ti `SpellRules.TargetFilters`, `Battle.Effects.Reaches`) for Hold Undead by CRE GENERAL 4 and opcode 185's IDS match. The same table limits: effects 3, 31, 87 (Hold Person, Charm Person...) to races 1-7; 83 to races 1-7 and 12; 61, 108 to race 14; 30 to the caster's side; 35, 38, 71 to the other side; 70, 81 to the caster's side with no enemy within 28 sixteenths. The port's SPLs (e.g. Hold Person opcode 175, any creature) take everyone.

## Why
DS1 rules: a Hold Person on a monster does nothing in DS1 but holds it in the port, which makes these spells much stronger against monsters.

## Approach
1. Map DS race to a CRE stat the effects can match (CRE RACE byte, IDS 4, or a set of values), or wrap the effect in opcode 318/324 immunities per race.
2. Side filters: projectile/effect target flags (EA match, IDS 2) where GemRB supports them.

## Done when
A scenario shows Hold Person holding a human and not a non-person monster; the side filters as far as GemRB allows.

## Decision (user, 2026-12-11)
Go by the 2e book rules: each spell's targets follow its description in the Player's Handbook (`D:\Downloads\gemrb\2e pdfs\TSR 2101 - Player's Handbook.pdf`; DS books first where they change a spell), not DSUN.EXE's table where the two differ. E.g. Hold Person / Charm Person: humans, demihumans and humanoids (book) against DS races 1-7 (DS1); Haste / Slow: the creatures in the area (book) against one side (DS1). Record each spell's book rule and page in the task, then build those filters as far as GemRB allows.

## Book rules (2026-12-11)
DSUN.EXE effect ids are the SPIN ids (DS1 `spells.json`). Pages are the PDF pages of the extracted text (`work/2e-text/<book>/pNNNN.txt`); "DS box" = `tsr02400` Dark Sun boxed set (Rules Book), PHB = TSR 2101.

| SPIN | Spell | DS1 filter (80F5:1CF7) | Book rule | In the port |
|---|---|---|---|---|
| 87 (P2), 31 (W3) | Hold Person | races 1-7 | DS box p97: "all player character races except thri-kreen, plus aarakocra, anakore, belgoi, and gith" (PHB p308: bipedal humans, demihumans, humanoids of man size or smaller) | 87 built: opcode 185 matching GENERAL 1 HUMANOID; 31 has no DS1 SPL |
| 3 (W1) | Charm Person | races 1-7 | DS box p92: "all PC races except thri-kreen, plus the belgoi" (PHB p263) | no DS1 SPL (no DS1 caster); DS2's DSSP003 is unfiltered: follow-up |
| 83 (P2) | Charm Person or Mammal | races 1-7, 12 | PHB: a person (as Charm Person) or a mammal | no SPL |
| 61 (W5), 108 (P4) | Dismissal, Abjure | race 14 | PHB: a creature from another plane | no SPL |
| 30 (W3) | Haste | caster's side | PHB p307: 1 creature/level in a 40-ft cube, those closest to the centre first, any side | no DS1 SPL; DS2's is an allies circle: follow-up |
| 38 (W3), 35 | Slow, Minor Malison | other side | PHB p315 Slow: 1 creature/level in a 40-ft cube, closest first | no DS1 SPL |
| 70 (P1) | Bless | caster's side, no enemy within 28 | PHB p425: friendly creatures in a 50-ft cube "not already engaged in melee combat" | allies circle (DSPA200) as before; the melee exclusion is not ported (no GemRB per-target "in melee" filter) |
| 71 (P1) | Curse | other side | PHB p425: "cast upon enemy creatures" | built: enemies-only circle DSPE200 (PRO area flag PAF_ENEMY 0x40; neutrals are not hit) |
| 81 (P2) | Aid | caster's side, no enemy near | PHB: one creature touched | no SPL |

DS1 has no aarakocra, anakore, belgoi or gith records, so the DS person rule is the DS race 1-7 rule for DS1. Race-12 records named like people (Slave, Worker, Guard 248, Wagon Guard, Tribesman, Drummer, ...) stay non-persons: DS1 stores them as monsters, and what they are is not checked (follow-up).

## Result
Built by the book rules above, for the DS1 SPLs the port has. A person is CRE GENERAL 1 HUMANOID: `actors.cre_general` writes it for DS races 1-7 (both games' CREs), `pregens.pc_general` and `DSCharGenRules` for every PC but a thri-kreen (255 MONSTER). DSSP087 Hold Person holds with opcode 185 matching IDS 3 GENERAL 1; DSSP071 Curse explodes through `DSPE200`, an enemies-only circle (`PAF_ENEMY` 0x40). `spells.py --selftest` checks both. Scenario `ds1_hold_person_persons_only`: a Gladiator (D1C00083, race 1) is held, a Thrikreen (D1C00215, race 8) is not; Curse cast at the hostile Gladiator worsens its save vs death 13 -> 14 and leaves the party's [8, 14, 10, 13] alone. `harness.py --prove`: main's game FAIL 6/8, this build PASS 8/8; `hold_undead_undead_only` still PASS 10/10. Not done here: Charm Person, Haste, Slow, Charm Person or Mammal, Dismissal, Abjure, Minor Malison and Aid have no DS1 SPL; Bless's "not already in melee" has no GemRB filter; GemRB's `Actor::Resurrect` resets GENERAL to 1, so a raised thri-kreen PC counts as a person. Follow-ups: [ds2-spell-target-filters](/tasks/ds2-spell-target-filters.md), [ds1-race12-persons](/tasks/ds1-race12-persons.md).

