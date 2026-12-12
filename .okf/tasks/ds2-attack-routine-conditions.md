---
type: task
title: 'DS2 attack routine: condition 4 and the melee penalty 0x5DE34'
description: 'DS2''s who-hits routine drops the weapon enchantment from to-hit (and damage) under condition 4 and adds a melee penalty from 0x98:0x2D9; identify both and port them if they matter.'
status: draft
task_state: done
parent: ds2-weapon-to-hit-rule
priority: 8
size: S
depends_on: []
touches: [tools/items.py]
tags: [ds2, combat, fidelity]
verify_none: research only; nothing ported (both rules unreachable in the port today, follow-ups proposed)
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# DS2 attack routine: condition 4 and the melee penalty

**Opened (agent, 2026-12-12):** follow-up of [ds2-weapon-to-hit-rule](/tasks/ds2-weapon-to-hit-rule.md) (see its Evidence). In DS2's DSUN.EXE ovr4, file 0x5C742 calls `0x608:0x20` (the ovr24 condition check) with condition 4 on the attacker: when set, the enchantment (+0x16) is not added to to-hit; the hit roll 0x5CF2B does the same for the damage enchantment, for the attacker or the target. A melee attack also adds local 0x5DE34: minus `0x98:0x2D9`(file 0x1D329) of the attack's slot entry, floored at 0, unless the attacker's charrec +0x10 has 0x200.

**Justification:** if condition 4 is a common spell state (e.g. an anti-magic or negation effect) or 0x5DE34 is a two-weapon/encumbrance penalty, the port's DS2 fights hit more often than DS2's.

## Do
- Name condition 4 (DS2 spell/condition tables, `creature-spell-sets.md` "DS2 durations") and what `0x98:0x2D9` returns.
- Port each one that a DS2 player meets, or record why not.

## Done when
Both are identified with evidence here, and ported (with a DS2 scenario) or closed as not reachable.

## Evidence (2026-12-12)
DS2 `DSUN.EXE` (`D:\Downloads\gemrb\games\Dark Sun 2`), read with `tools/x86dis16.py`; DGROUP at file 0x4D000.
- **Condition 4 = "Anti Magic Shell"**: DS2's condition name table (`spells.DS2_CONDITION_NAMES` 0x41B0B is code 5 'Armor'; the 31-byte rows before it are 0 None, 1 Acid, 2 Adrenalin Control, 3 Animal Affinity, 4 Anti Magic Shell). The only records with effect byte 4 (spell-catalogue-ds2.md `eff`) are SPIN 69 ANTI MAGIC SHELL (wizard 6, 1 turn a level) and 108 MORDENKAINEN'S DISJUNCTION (wizard 9, instant). Neither is in `spells.DS2_SPELLS`: no DS2 creature set casts them, no roster book holds them, and no DS2 One-use Scroll carries 69 or 108 (`item_records.json` quantities: ... 64, 68, 70 ... 106, 109 ...). Only a DS2 preserver could get them by picking one at level-up (wizard 6 needs level 12, under DS2's cap 15), and the port has no SPL for either. So under DSUN, a shelled attacker loses its weapon enchantment to-hit, and an attack loses its damage enchantment when either side is shelled (fits 2e AMS: magic does not work inside). In the port nothing can be shelled today.
- **`0x98:0x2D9` = the creature's DEX reaction/missile adjustment**: `push 1; push id; call 0x98:0x4A0` -> byte `+0x19+k` of the creature's 0x31-byte resident record (k=1: DEX; 9 when the id is no creature), then `byte [ds:0x84C + DEX]`. DGROUP 0x84C (26 rows) = 0,-6,-4,-3,-2,-1, ten 0s (DEX 6-15), +1,+2,+2,+3,+3,+4,+4,+4,+5,+5 (2e PHB Table 2, rows 0..25). Its siblings 0x2F2/0x30B/0x324 read 0x866 (DEX AC adj, +5..-6), 0x880 (k=2) and 0x89A (k=4, WIS magic-defence adj -6..+4).
- **0x5DE34(n, who) is DS2's two-weapon rule, a bonus**: called at 0x5C78C only for a melee attack (`[bp+0xE] <= 1`) with `n = [bp-0x16]`, `who = si` (the routine's first argument, the attacker). `n` comes from 0x5D73B, which counts the attacker's weapon slots (+2 == 1, kind 0x11) whose base type (+6) is melee (1): the number of melee weapons wielded. 0x5DE34 returns 0 when the attacker's charrec +0x10 has 0x200 (the **ranger** class bit, ds2-field-map.md / skill-checks.md) or `n <= 1`, else `max(0, -DEXadj)`, and the caller **adds** it to the to-hit bonus `[bp-8]` (the same local as the weapon enchantment; THAC0 - `[bp-8]` goes to the roll). So a non-ranger fighting with two melee weapons gets +1..+6 to hit at DEX 5..1 and nothing at DEX 6 and up. There is no two-weapon penalty on this path (it reads like 2e's "reaction adjustment modifies the two-weapon penalty" with the base penalty and the sign lost).
- **Who meets it**: no DS2 monster (`monsters.json`: the only DEX <= 5 is FHalfelf rdff 307 at DEX 0, row 0 = 0). DS2 roster/default party DEX 15-21. Port chargen: abracerq bounds the roll 8-20 before racial modifiers and half-giants take DEX -5 (`rules.RACES`), so a custom half-giant non-ranger with a DEX roll of 8-10 (DEX 3-5) dual-wielding melee weapons would get +3..+1 in DSUN. Every other PC has DEX >= 6.
- **Port today**: GemRB's dual-wield to-hit comes from `stylbonu.2da` (`GameData::GetWeaponStyleBonus`, TWOWEAPON-<stars> rows); only `unhardcoded/bg2` ships one, darksun none, so the port applies no two-weapon change at all, the same as DSUN for DEX >= 6.

**Result (2026-12-12):** both identified; nothing ported. Condition 4 (Anti Magic Shell) has no source in the port (spells 69/108 unported, only reachable by a level-12+ DS2 preserver's level-up pick), proposed as [ds2-anti-magic-shell](/tasks/ds2-anti-magic-shell.md) with the enchantment rule. 0x5DE34 differs from the port only for a half-giant non-ranger with DEX 3-5 dual-wielding (+1..+3 to hit in DSUN), proposed as [ds2-two-weapon-low-dex-bonus](/tasks/ds2-two-weapon-low-dex-bonus.md).
