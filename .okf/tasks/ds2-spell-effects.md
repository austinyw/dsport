---
type: task
title: 'DS2 spells: port the effects of the 26 no-effect SPLs and DS2.EXE ranges'
description: 'ds2-spell-spl writes 49 DS2 SPLs; 26 (buffs, cures, charms, curses, symbols, walls, Web, Entangle, ...) have no effect yet, and DS2-only spells have no per-level range.'
status: draft
task_state: done
parent: ds2-spell-spl
priority: 5
size: L
depends_on: [/tasks/ds2-spell-spl.md]
touches: [tools/spells.py]
tags: [ds2]
verify: [ds2_spell_conditions]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS2 spells: port the effects of the no-effect SPLs and DS2.EXE ranges

**Opened (agent, 2026-12-04):** follow-up of [ds2-spell-spl](/tasks/ds2-spell-spl.md).

## Goal
Every DS2 set spell in `tools/spells.py` `DS2_SPELLS` does what DS2 does, at DS2's range.

## Context
- `NONE` entries (castable, no effect): Charm Person 3, Grease 8, Blur 13, Web 25, Charm Monster 40, Fire Shield 43, Globe of Invulnerability 74, Prismatic Spray 91, Prismatic Wall 101, Level Drain 105, Bless 116, Entangle 120, Channel Stench 131, Silence 15 Feet 141, Steal Breath 143, Dispel Magic 151, Heat Exhaustion 152, Bestow Curse 159, Cure Serious Wounds 171, Thorns of Binding 189, Cure Critical Wounds 195, Heal 211, Harm 212, Symbols 229-231.
- The catalogue's `eff` column (DS2 condition code) names the effect; the codes (e.g. 22, 65, 66, 68, 69) need reading in DS2.EXE (the DS1 meanings are in the yuan-ti exe reference). Cures have no dice in the catalogue.
- Simplified so far: Chain Lightning, Blade Barrier, Firestorm, Improved Slow hit one target (chain / wall shapes not ported); Incendiary Cloud is one burst, not a 5d2-round cloud; Flaming Arrow's "5d6 (div5)" is read as a flat 5d6.
- Ranges: `DS2_RANGE_PER_LEVEL` has DS1's values for the shared spells only; DS2-only spells with catalogue range 0 (Hold Monster, Feeblemind, Prismatic Spray, Channel Stench) get IE range 1. Read DS2.EXE's spell records (DS1: DSUN.EXE file 0x41F77 + 0x20 * (id - 1)).
- Healing spells need the AI to target allies ([ds2-dscombat](/tasks/ds2-dscombat.md)).

## Done when
No `NONE` entry is left for a spell a DS2 creature casts, DS2 per-level ranges come from DS2.EXE, and `spells.py --selftest` checks one condition and one range against DS2.EXE.

**Note (ds2-roster-spells-records, 2026-12-04):** `DS2_SPELLS` now also holds the roster preservers' spellbook spells (`DS2_ROSTER_BOOK`, 57 SPLs). Six more have no effect yet: Armor 1, Wall of Fog 12, Detect Invisibility 14, Glitterdust 17, Invisibility 18, Haste 30 (Chill Touch 4 is a plain 1d4, save vs spells; Stinking Cloud 23 = DS1 23).

## Outcome (agent, 2026-12-05)
- Every DS2 SPL a creature casts now has an effect; only Wall of Fog 12 (roster book, a wall) stays `NONE`. The mapping (DS2 condition code -> IE opcode) is in creature-spell-sets.md "DS2 conditions".
- The effect codes are DS2's own: DSUN.EXE names them at `0x41B0B + 31 * (code - 5)` (`spells.ds2_condition_name`), e.g. 20 Controlled (charm), 66 Cannot Move, 68 Can't Cast.
- DS2 keeps its spell records in RESOURCE.GFF (`0x120E8`, 73 bytes), not in the exe: `DS2_RANGE_PER_LEVEL` now comes from there (17 spells), so Hold Monster, Feeblemind and Prismatic Spray no longer have IE range 1.
- `spells.py --selftest` checks `DS2_EFF` against the catalogue, four condition names against DS2's DSUN.EXE, and every range and per-level range against RESOURCE.GFF.
- Follow-ups (proposed): [ds2-spell-walls](/tasks/ds2-spell-walls.md), [ds2-spell-durations-exe](/tasks/ds2-spell-durations-exe.md) (the guessed durations, Fire Shield's return, Prismatic Spray's colours).

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: The new scenario tests/scenarios/ds2_spell_conditions.json casts Cure Serious Wounds, Haste and Steal Breath with raw `do ForceSpellRES` steps on Player1, which runs the engine action directly. Rewrite it so the spells go through a real path: either a DS2 creature whose combat script casts these spells at the party (the path the task says it stands in for), or a party member casting them from the spellbook through the GUI. Keep the current checks on HP and IE_STATE_ID (hasted, silenced).

- check-done-when: pass - `spells.py --selftest` printed `selftest: ok (18 DS1, 57 DS2 spells)`, `selftest_ds2_exe()` returned `[]` after reading DS2's DSUN.EXE and RESOURCE.GFF, and only Wall of Fog 12 (roster book, not cast by a creature) is still `NONE`.
- check-scenarios: fail - `ds2_spell_conditions` passed on my run, but all three casts are raw `{"do": "ForceSpellRES(...)", "who": 1}` steps, not a player casting from the spellbook or a creature's combat script firing.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the new `ds2_spell_conditions.json` and changes no existing scenario.
- check-todo-delta: n/a - the branch changes `tools/spells.py` (spell file generation), not a ds1_/ds2_ script translator or script patches.
- check-followups: pass - `ds2-spell-walls` (wall/chain/cloud shapes) and `ds2-spell-durations-exe` (guessed durations, Fire Shield, Prismatic Spray) are both outside this task's "Done when".

## Needs user (agent, 2026-12-05, after verifier fail 1)

The verifier wants the three casts to go through a real path. None exists in the build yet for these spells:
- **Party cast through the GUI**: the port has no spell-casting GUI at all (`gemrb/GUIScripts/darksun/` has no spellbook or cast button; grep for `SpellCast`/`SpellPressed` finds nothing).
- **A DS2 creature's combat script**: DS2 creatures run DS1's `DSCOMBAT` (`gemrb/baf/DSCOMBAT.baf`), which only checks `HaveSpellRES` for the 17 DS1 set resrefs (DSSP009 019 023 028 033 046 054 059 073 079 087 096 109 115 120 132 137). Cure Serious Wounds 171, Steal Breath 143 and Haste 30 are not among them, so no DS2 creature casts them until [ds2-dscombat](/tasks/ds2-dscombat.md) (open) generates a DS2 variant. The one accidental overlap is Entangle DSSP120 (DS1's Poison id, a touch spell in DSCOMBAT), which a set-7 caster (Draxan, Templar) would cast at a PC in reach.
- **Haste 30** is in no creature set at all (only the roster preservers' book, `DS2_ROSTER_BOOK`), so the only real path for it is a party cast GUI, which does not exist.
- The merged DS1 scenario `creature_spell_damage` uses the same `ForceSpellRES` step for Magic Missile and Fireball.

Question: which way?
1. **(recommended)** Merge this task on its "Done when" (selftests against DS2.EXE / RESOURCE.GFF, which the verifier passed) with `ds2_spell_conditions` dropped or kept as an effect check, and move the real-path cast check into [ds2-dscombat](/tasks/ds2-dscombat.md)'s "Done when" (Aravinda casting Cure Serious Wounds on an ally, a set-8 Templar casting Steal Breath at the party). Haste via the party waits for a cast GUI ([ui-spellbook-windows](/tasks/ui-spellbook-windows.md), open).
2. Park this task (`depends_on` ds2-dscombat) and rewrite the scenario after the DS2 combat AI lands; the Haste check is then dropped.
3. Accept `ForceSpellRES` as the cast path here (as `creature_spell_damage` does) and tell the verifier so in this file.

## Done (user choice 1, 2026-12-06)
Done on its "Done when" (selftests against DS2.EXE / RESOURCE.GFF, which the verifier passed). `ds2_spell_conditions` stays as an effect check (`ForceSpellRES`, as `creature_spell_damage`). The real-path cast check moved into [ds2-dscombat](/tasks/ds2-dscombat.md)'s "Done when"; Haste through the party waits for [ui-spellbook-windows](/tasks/ui-spellbook-windows.md).
