---
type: reference
title: "2e Dark Sun: gladiator and psionicist rules"
description: "Gladiator weapon rules and psionicist proficiency slots, THAC0 and saves from the Campaign Setting and the Complete Gladiator's Handbook, compared with the port."
status: draft
tags: [reference, rules, gladiator, psionicist, proficiencies, 2e]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-26T22:00:00Z
sources:
  - id: cs-p24
    resource: "Dark Sun Campaign Setting, Revised and Expanded, book page 24, Gladiator (pdf page 156)"
  - id: cs-p15-16
    resource: "Dark Sun Campaign Setting, Revised and Expanded, book pages 15-16, Tables IV-VIII of The Way of the Psionicist (pdf pages 245-246)"
  - id: cgh
    resource: "The Complete Gladiator's Handbook, pages 8-17 (kits) and 52 (weapon slots)"
---

# 2e Dark Sun: gladiator and psionicist rules

## Gladiator (CS p24)
- Warrior group: PHB fighter rules where not contradicted, so warrior proficiency slots (4 initial, +1 per 3 levels); XP as the PHB paladin/ranger table (DS1 uses the fighter row, see [Character rules](/gameplay/character-rules.md)); prime STR, 10% XP bonus at 16.
- **Proficient with every weapon**: never a non-proficiency penalty.
- **May specialize in any number of weapons**, paying the proficiency slot plus the specialization slots for each.
- +4 to punching and wrestling rolls; armor optimization +1 AC per 5 levels (in armor only, from level 5); followers at 9. All races except aarakocra.
- The Complete Gladiator's Handbook adds kits (each fixes some weapon proficiencies or a bonus specialization) and arena rules; it has no separate slot table and defines no weapon groups. No Dark Sun weapon groups were found in the indexed books.
- Port: gladiator = fighter kit, star cap 5 in every weapon, warrior slots. Not yet modeled: "no non-proficiency penalty" (clskills NO_PROF) and the unarmed and AC bonuses.

## Psionicist (CS p15-16)
- **Proficiency slots (Table VIII)**: weapon 2 initial, +1 per 5 levels (5, 10, 15, 20), non-proficiency penalty -4; nonweapon 3, +1 per 3 levels. The port's profs.2da (2 per 5) matches.
- **THAC0 (Table IV)**: 20 20 19 19 18 18 17 17 16 16 ... 11 at 20, i.e. the rogue rate (-1 per 2 levels). The port's rogue rate matches.
- **Saves (Table V)**, death/wand/poly/breath/spell: 1-4: 13 15 12 16 15 · 5-8: 12 13 10 15 14 · 9-12: 11 11 8 13 12 · 13-16: 10 9 7 12 11 · 17-20: 9 7 6 11 9 · 21+: 8 5 5 9 7. This is not the rogue table (PHB rogue 1-4: 13 14 12 16 15). The port gives psionicists SAVEROG from the exe formula, which DS1 uses; keep it (exe wins), but the book table is here if DS2 or a rules choice needs it.
- XP table VI: 2,200 for level 2, doubling to 16,500 at 5 and 30,000 at 6 (d6 hit dice); DS1's psionicist row comes from the exe.

## Defiler vs preserver
DS1 has only preservers as PC wizards (`MAGE`). Defilers (CS Table V: elf, half-elf, human) are not a DS1 player class; the defiling rules belong to a later spells task.
