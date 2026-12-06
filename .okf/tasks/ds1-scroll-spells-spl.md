---
type: task
title: 'DS1: convert the 18 scroll spells without an SPL so their scrolls can be copied'
description: 'Only Turn Pebble to Boulder (DSSP054) of the 19 DS1 wizard scroll spells has an SPL, so the other 18 scrolls stay plain items with no cast or learn header. Convert those spells in tools/spells.py.'
status: draft
task_state: done
parent: ds1-scroll-learning-int
priority: 5
size: L
touches: [tools/spells.py, tools/items.py, tests/scenarios/difficulty_monster_tohit.json]
verify: [difficulty_monster_tohit, scroll_learning]
tags: [rules, spells, items]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T00:00:00Z
---

# DS1: convert the 18 scroll spells without an SPL so their scrolls can be copied

## Context
[ds1-scroll-learning-int](/tasks/ds1-scroll-learning-int.md) made DS1 wizard scrolls copyable (`items.scroll_headers`: a cast header plus an opcode-147 learn header). It only does this when the spell has an SPL in `spells.SPELLS`, and only the creature spell sets' spells have one. Of the 19 scroll spells (record `quantity` = DS1 spell id, RDFF 1400-1418), only 54 Turn Pebble to Boulder is converted. The missing ones are 1 Armor, 5 Color Spray, 6 Enlarge, 12 Wall of Fog, 20 Mirror Image, 25 Web, 27 Dispel Magic, 29 Flame Arrow, 32 Hold Undead, 34 Melf's Minute Meteors, 39 Spirit Armor, 45 Fire Shield, 48 Minor Globe of Invulnerability, 51 Rainbow Pattern, 53 Stoneskin, 64 Hold Monster, 66 Monster Summoning III, 67 Summon Shadow (catalogue: `ref/opends/docs/catalogues/spell-catalogue-ds1.md`). Most of them are buffs, holds or summons, not damage, so they need new effect mappings.

## Approach
1. Add the spells to `spells.SPELLS` with GemRB opcodes for their DS effects (follow `.okf/gameplay/creature-spell-sets.md` "Spell files").
2. The scrolls then get their headers with no other change. Update the `difficulty_monster_tohit` step that expects only DI01416 to be readable.
3. PC preservers have no spellbook yet (chargen gives them no wizard spells), so check how this fits with PC spellcasting.

## Done when
All 19 DS1 wizard scrolls are copyable and castable, and all scenarios pass.

## Outcome (2026-12-06)
- `spells.SPELLS` has the 18 spells (36 DS1 SPLs); effects, durations, charges and per-level ranges from DSUN.EXE's power records as yuan-ti reads them; mapping in [creature spell sets](/gameplay/creature-spell-sets.md) "DS1 scroll spells". `HIT_FX` read from the exe (four helps have no hit object: sound only). Summons (opcode 67, the three Monster Summoning III creatures split the shared roll) appear at the caster; `build_game` builds their CREs (D1C00153 was placed nowhere). Self spells target the caster in the SPL and the scroll's cast header. Enlarge and Wall of Fog are castable and do nothing (DS1's Enlarged only scales hide/climb; a wall object).
- Checks: `spells.py --selftest` ok (new checks: every scroll spell has an SPL, Color Spray's fixed cone, summon probabilities, Armor sound-only, Stoneskin skins); DS2 SPLs/PROs and the 18 old DS1 SPLs are byte-identical to main. `difficulty_monster_tohit` now wants exactly DI01400-DI01418 readable; `scroll_learning` checks Armor's scroll teaches DSSP001.
- Approach 3 (PC preservers): a preserver who reads a scroll gets the spell in GemRB's mage spellbook (`scroll_learning`), so copying works with no chargen spells; giving new preservers starting spells is outside this task.
- Suites on fe19f531 (later commits docs only): `harness.py --all` 136/136 (flaky, passed on rerun: cinematic_screen, creature_spell_pick, search_flag); `--all --ds2` all but ds2_death_give and ds2_journal_end, both "no done event" while loading D2RG44's creature scripts with 15 GemRB instances on the machine (pitfall, [ds2-temple-creature-script-size](/tasks/ds2-temple-creature-script-size.md)); the branch's DS2 SPLs/PROs are byte-identical to main's.
- Follow-ups: [ds1-hold-undead-only](/tasks/ds1-hold-undead-only.md), [ds1-scroll-spell-scenarios](/tasks/ds1-scroll-spell-scenarios.md).

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: ds1-scroll-spells-spl: ds1: flaky (passed only on rerun): guarded_talk ds1-scroll-spells-spl: ds2: accepted failures (they fail in main's baseline too): ds2_death_give, ds2_journal_end ds1-scroll-spells-spl: ds2: flaky (passed only on rerun): ds2_allegiance, ds2_tapestry ds1-scroll-spells-spl: merge refused (nothing merged), the suite gate (finish-suite-gate): task ds1-scroll-spells-spl has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - Dumping the built `DI01400`–`DI01418.ITM` showed each of the 19 scrolls has a 1-charge cast header and an opcode-147 learn header, each pointing at a `DSSP*.SPL` that exists; my one-off `build/verify_cast.json` run used two scrolls in-game: Monster Summoning III brought in DS156, Spirit Armor took the preserver's AC from 10 to 4, and both scrolls were used up; `spells.py --selftest` printed "ok (36 DS1, 57 DS2 spells)"; `harness.py --all` printed "136/136 passed in 816s (-j4)", with guarded_talk flaky (passed on rerun).
- check-scenarios: pass - The two changed steps (in `difficulty_monster_tohit` and `scroll_learning`) read the built game's item data through `GemRB.GetItem` (which scrolls are readable, and Armor teaching DSSP001), not values the scenario set itself; `scroll_learning`'s existing steps still learn the spell by using the scroll, and both scenarios passed in my run (14s and 40s).
- check-loosened: pass - `git diff main...HEAD -- tests/` changes only those two py asserts: the readable-scroll check widens from just DI01416 to exactly DI01400–DI01418, and the Armor check flips from "not readable" to "readable and teaches DSSP001"; no wait or timeout changed.
- check-todo-delta: n/a - The change is to `tools/spells.py`, `items.py` and `build_game.py` (spell and item building), not the ds1/ds2 script translators or script patches.
- check-followups: pass - `ds1-hold-undead-only` (undead-only targeting, which needs an undead mark on creatures) and `ds1-scroll-spell-scenarios` (in-game checks of each spell's effects) both go beyond "copyable and castable, all scenarios pass".
