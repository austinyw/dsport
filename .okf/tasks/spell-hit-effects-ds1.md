---
type: task
title: 'Spell damage shows and sounds like DS1 (hit animation and sound per element)'
description: 'spell-hit-animations silenced GemRB''s BG2 hit effects (damage.2da of *, silent FIRE.wav, HIT_05-07.wav). Find what DS1 itself plays when a spell hits (DSUN.EXE, the spell''s element) and ship that instead.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/spell-hit-animations.md]
touches: [tools/spells.py]
verify: [creature_spell_damage]
tags: [spells, gui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# Spell damage shows and sounds like DS1

## Goal
A spell hit looks and sounds as in DS1: if DS1 plays an animation or sound on the target per element (fire, cold, electricity, magic), convert it and point `damage.2da`'s MAIN/SPARKS rows and the `FIRE` / `HIT_05`-`HIT_07` sounds at it.

## Context
- spell-hit-animations (2026-12-03): `tools/spells.py` writes `damage.2da` with `*` in every row and 50 ms silent `FIRE.wav`, `HIT_05.wav` (electricity), `HIT_06.wav` (cold), `HIT_07.wav` (magic), because GemRB hardcodes those names (Actor::PlayDamageAnimation, Actor::PlayHitSound).
- Weapon hits also look for GemRB's `HIT_0<type><armor letter>` (e.g. `HIT_03A`, crushing on armor 0, 3x in bout_pacing, 2026-12-03); same choice: DS1's weapon hit sound or a stand-in.
- [Creature spell and psionic sets](/gameplay/creature-spell-sets.md), "Spell files", "Hit effects".

## Done when
Fireball and Magic Missile on a creature play DS1's own hit visual/sound (or the task records, with the DSUN.EXE evidence, that DS1 plays none), and `creature_spell_damage` logs no missing resources.

Result (2026-12-04): DS1 plays a hit visual and sound per spell, not per element: the DSUN.EXE power record's hit object (+0x14, or the AoE template's FX object when -1) and hit sound (+0x16, BVOC 94-98). `spells.HIT_FX` (selftest cross-checks DSUN.EXE) puts opcode 215 `D1E<oid>` and 174 `D1S<nnn>` first in every DS1 SPL header; `build_game` writes the BAMs with `sprites.effect_bam`. `creature_spell_damage` casts both through the game's cast path (Player1's ForceSpellRES at Player2, ForceSpellPointRES at Player3's spot: cast, projectile, area, hit), checks the HP loss, logs D1E08211/D1S097 (Magic Missile) and D1E08405/D1S095 (Fireball), no missing D1E/D1S, and its `fireball_hit` shot (taken the tick Player3 loses HP) shows DS1's flames on the creatures in the blast. (Fix after verifier fail 1: real casts, D1E08405 expect, shot timed on the hit, and tools/build_game.py / spells.py back to LF: the CRLF churn was not intended.) damage.2da and the silent FIRE/HIT_05-07 stay (GemRB's own per-type effects). Follow-ups: spell-cast-missile-fx-ds1, ds2-spell-hit-effects, weapon-hit-sound-ds1.

## Verifier

### Verifier fail 1 (2026-12-05)

Reasons: The changed scenario creature_spell_damage proves the hit effects only through a raw `do ApplySpellRES("DSSP009"/"DSSP028",Myself)`, not through a cast the game makes (for example an enemy's combat script SpellRES, or the player casting through the spell UI, at another creature), so the projectile and area path that real Fireball and Magic Missile hits take is not covered. It also has no expect for Fireball's hit visual (`Found 'D1E08405\.bam'`), and the `fireball_hit` shot does not visibly show the "fire splat on each target" the task claims. Drive the casts the way the game does, assert D1E08405 for Fireball, and check the shot or correct the claim in the task file. Separately, check that the line-ending churn in tools/build_game.py and tools/spells.py was intended.

- check-done-when: pass - My `harness.py creature_spell_damage` run passed and its log loads D1E08211/D1S097 (Magic Missile) and D1E08405/D1S095 (Fireball) with no missing D1E/D1S, FIRE or HIT_ files; `spells.py --selftest` printed `selftest: ok (18 DS1, 49 DS2 spells)` after cross-checking HIT_FX against DSUN.EXE.
- check-scenarios: fail - The changed `creature_spell_damage` applies both spells with a raw `do ApplySpellRES(...,Myself)` instead of the game's casting path (the combat script's SpellRES, `tools/dscombat.py:108`), has no expect for Fireball's hit visual D1E08405, and its `fireball_hit` shot shows no fire splat on the target I could see.
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds log, no_log and shot steps to creature_spell_damage, and no existing expect, wait or timeout is changed or removed.
- check-todo-delta: n/a - The branch changes spells.py, sprites.py and build_game.py, not the ds1_/ds2_ script translator or script patches.
- check-followups: pass - The three filed tasks are new scope: hit effects for DS2 spells (ds2-spell-hit-effects), cast and missile visuals (spell-cast-missile-fx-ds1) and weapon hit sounds (weapon-hit-sound-ds1), none of which are in this task's "Done when".

### Verifier fail 2 (2026-12-05)

Reasons: the verifier passed it, but session.py finish refused: spell-hit-effects-ds1: ds1: flaky (passed only on rerun): place_effect spell-hit-effects-ds1: merge refused (nothing merged), the suite gate (finish-suite-gate): ds2: no suite receipt (D:\Downloads\gemrb\dsport\.claude\worktrees\spell-hit-effects-ds1\build\receipt-ds2.json): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --all --ds2` in the worktree (after its build), commit, then finish again task spell-hit-effects-ds1 has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - My run of `harness.py creature_spell_damage` exited 0: Magic Missile cast at Player2 took 6 HP (10->4), Fireball took 1 HP from Navo (11->10), the expects for D1E08211, D1S097, D1E08405 and D1S095 passed, the no-missing D1E/D1S check passed, and `spells.py --selftest` printed `selftest: ok (18 DS1, 49 DS2 spells)`.
- check-scenarios: pass - `creature_spell_damage` now has Player1 cast at other party members with ForceSpellRES / ForceSpellPointRES (the cast, projectile and blast-area path a combat script's SpellRES takes), checks real HP loss with py steps, has the D1E08405 expect, and my `fireball_hit` shot shows DS1's red flames at Player3's spot.
- check-loosened: pass - `git diff main...HEAD -- tests/` shows the old self-targeted ApplySpellRES steps swapped for stronger cast-and-hit checks (Magic Missile at least 2 damage to another target, caster unhurt, Fireball hurts its target), and no existing check was loosened.
- check-todo-delta: n/a - The branch changes only tools/spells.py, sprites.py and build_game.py, not the ds1_/ds2_ script translator or script patches.
- check-followups: pass - The new tasks ds2-spell-hit-effects, spell-cast-missile-fx-ds1 and weapon-hit-sound-ds1 cover DS2 spells, cast/missile visuals and weapon hit sounds, none of which is in this task's "Done when" (and the line-ending churn is gone: `git diff main...HEAD --numstat` shows 4/0, 66/12 and 3/2 lines changed in the tools files).

**Question (workers.py):** the verifier sent this task back 2 times. Fix it by hand, rewrite its "Done when", or merge it anyway (`session.py finish --force`, yours alone)?

**Answer (user, 2026-12-05):** reopen. Merge main (place_effect is fixed there, 03a8b73), add the `verify:` line, run `harness.py --all --ds2` for the DS2 receipt, then finish.
