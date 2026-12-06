---
type: task
title: 'DS2 default party: PSI, AC, starting HP, weapons and gold as the captures show'
description: 'Compare the port''s DS2 default party at game start with the captures'' PSI, AC, current HP (Thy''rokh 47/72), weapons and 5,000 gold, and fix or file each difference.'
status: draft
task_state: done
parent: ds2-roster-party-portraits
priority: 6
size: S
depends_on: []
touches: [gemrb/pregens/parties_ds2.txt, tools/pregens.py, tests/scenarios/ds2_new_game.json]
verify: [ds2_new_game]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T00:00:00Z
---

# DS2 default party: PSI, AC, starting HP, weapons and gold as the captures show

**Opened (agent, 2026-12-05):** follow-up of [ds2-roster-party-portraits](/tasks/ds2-roster-party-portraits.md), which matched names, order, race, sex, alignment, classes, levels, abilities, EXP and max HP of the four to [DS2 screen captures](/reference/ds2-captures.md) "Default party" (all equal after the alignment fix).

## Not compared yet
| | Ar'Anda | Terrannus | Thy'rokh | Gerakis |
|---|---|---|---|---|
| PSI (record +12 = combat +2) | 96 | 31 | 33 | 27 |
| AC | 4 | 2 | 0 | 5 |
| HP at start | 48/48 | 64/64 | **47**/72 | 165/165 |
| Weapons | Sling, Dagger, +1 Longsword | +1 Longsword | +1 Chatchka, +1 Gythka | +4 Dragonsbane, +1 Longsword |

Party gold 5,000. Where the 47 HP and the equipment come from (CHARSAVE.GFF item chunks per CHAR id, or a start script) is not known.

## Do
- Check each row against the port's game start (`ds2_new_game`), find the source of each value in CHARSAVE.GFF / the start script, and fix or file each difference; add the checks to `ds2_new_game`.

## Done when
`ds2_new_game` checks PSI, AC, current HP, the weapons and the gold of the default party against the captures, and passes.

## Result (agent, 2026-12-06)
Done: fixed or filed every row. `ds2_new_game` passes (run 20261206-054751).
- **Weapons and armour**: each CHAR RDFF in CHARSAVE.GFF carries its items as 23-byte item records. Each id is minus an OBJEX RDFF, so the item is `DI<id>.ITM`, and the record's last byte is the enchantment (`items.load_records`: DS2 ITMs now get the bonus and the name "+1 Longsword", which also applies to every DS2 item with 1-4 there). parties_ds2.txt `items` lists them with CRE slot words. pregens writes them identified, the best melee weapon selected. Checked: the item lists, identified, wielded +1 Longsword, +1 Longsword, +1 Gythka, +4 Dragonsbane, and the identified and unidentified names. The proficiencies now cover the carried longswords (Ar'Anda and Terrannus).
- **Current HP**: Thy'rokh `hp_now: 47` from the capture. The record stores 72, so the source of 47 is not known: [ds2-start-hp-gold-source](/tasks/ds2-start-hp-gold-source.md). Checked: 48 64 47 165.
- **Gold**: `build_game.DS2_START_GOLD = 5000` in DS2's GAM, from the capture; its source is in the same follow-up. Checked.
- **AC**: base AC (`ac`: 10, or 5 for thri-kreen, less the leg armour, which has no IE slot) plus the worn armour and shield. The port has no DEX AC at all (the demo's empty `dexmod.2da`), so the check is AC before DEX, 9 5 5 5. AD&D DEX AC gives the captures' 4 2 0 for three of the four: [dex-ac-table](/tasks/dex-ac-table.md).
- **PSI**: record +12 equals the captures' 96 31 33 27. It is kept as `psp` but not used until the PSP pool exists: [ds2-pregen-psp](/tasks/ds2-pregen-psp.md).
