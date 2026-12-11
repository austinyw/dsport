---
type: task
title: 'DS2 monster attack powers: breath, engulf and on-hit effects from the combat +0xE code'
description: 'DS2.EXE maps the special-attack byte to innate MONS powers (drake breath, elemental engulf, mind blast, umber hulk confusion, on-hit paralysis/burning); give the DS2 CREs those powers.'
status: draft
task_state: done
parent: ds2-special-defense-decode
priority: 5
size: M
depends_on: [ds2-special-defense-decode.md]
touches: [tools/actors.py, tools/build_game.py, tools/dscombat.py, tools/items.py, tools/spells.py, gemrb/baf_ds2/DSCOMBAT.baf, tests/scenarios, .okf/reference/2e-dark-sun/monster-defenses.md]
verify: [ds2_fire_drake_breath, ds2_dscombat_draxan, ds2_magma_golem_psionic_immunity, ds2_greater_elemental_weapon_immunity]
tags: [ds2, creatures, combat]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T14:00:00Z
---

# DS2 monster attack powers

**Opened (agent, 2026-12-10):** follow-up of [ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md).

## Why
[ds2-special-defense-decode](/tasks/ds2-special-defense-decode.md) found that combat +0xE is a monster power code. DS2.EXE ovr29+0x149 maps it to the catalogue's innate `MONS270-319` powers, by mode:
- mode 0: the creature's own power (Fire Drake 4d10 fire breath, Mind Flayer psionic blast, Umber Hulk confusion, elementals' engulf);
- modes 1-3: on-hit effects by attack index (No Attacks, Cannot Move, Burning, Paralyzed, Petrified, Bitten);
- mode 4: a retaliation (Magma Golem).

The tables are in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md), "DS2 codes in DS2.EXE". Without these powers, the DS2 drakes, golems, elementals, mind flayers and the umber hulk fight with weapons only.

## Do
1. Check which MONS powers the DS2 spell/SPL build already writes (`spells.py`, `DSSP<id>`). Write the missing ones from the catalogue rows.
2. Mode 0: give each code's creatures the power as an innate spell for their AI to cast. Modes 1-3: add on-hit effects (BG2: a weapon or creature effect on hit). Note the mode 2 `DS:0x420E` condition and the mode 4 bug as kept or dropped, with the reason.
3. DS2 scenario: a Fire Drake breathes fire at the party.

## Done when
Every code with a creature in `extract/ds2/records/monsters.json` has its power (or a written reason why not), and the scenario passes (`--ds2`).

## Result
**Done (agent, 2026-12-11).** `spells.MONS` writes the special-attack powers as `DSMN<id>.SPL` innate spells (`write_mons`, called from `build_game.py` for DS2; area powers are in DS2's `projectl.ids`). Mode-0 powers (`MONS_OWN`, codes 1-3, 6, 7, 9, 10, 12, 15, 17, 19, 20) go into the CRE as one memorised copy (`actors.mons_powers`), and DS2's DSCOMBAT casts them before its spells (`dscombat.mons_blocks`). On-hit powers (`MONS_ON_HIT`, codes 1-3, 8, 10, 11, 20) ride the natural weapon. Each power's probability is the share of attacks of its DS2 attack index (`actors.on_hit_effects`). Every code that has a creature in `monsters.json` is either ported or has a written reason in [Monster defenses](/reference/2e-dark-sun/monster-defenses.md), "Port of the attack byte". That covers the mode-2 `DS:0x420E` condition (assumed 287), mode 4 (dropped) and the no-op 292/301. Scenario `ds2_fire_drake_breath`. The five untraced simplifications: [ds2-monster-power-trace](/tasks/ds2-monster-power-trace.md) (proposed).

## Finish

### Finish refusal 1 (2026-12-11)

Reason: REFUSED conflict tools/items.py ds2-monster-attack-powers: merge conflict in tools/items.py: aborted. In the worktree run `git merge main`, resolve, retest, commit, then finish again. Auto-merging tools/items.py CONFLICT (content): Merge conflict in tools/items.py Automatic merge failed; fix conflicts and then commit the result.

Resolved (agent, 2026-12-11): `git merge main`; items.py and dscombat.py conflicted with main's line-ending churn and the aimed-cast tactics. The power blocks now follow `retreat_blocks()` (a fleeing creature runs before using a power), and selftest drops the old `SpellRES` count in favour of main's aimed-cast count (power blocks are removed from the text first). `dscombat.py --selftest` ok, DSCOMBAT.baf regenerated.
