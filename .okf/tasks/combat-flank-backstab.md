---
type: task
title: 'Combat: rear-attack bonus when the target is busy attacking someone else'
description: 'Stand-in for the 2e rear attack (+2 to hit, shield ignored) in stock GemRB: an attack counts as from behind when the target is attacking someone other than the attacker (user, 2026-12-08; no upstream PR, no facing). Data and scripts only.'
status: draft
task_state: done
priority: 4
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/override, gemrb/GUIScripts/darksun, tools/rearattack.py, tools/difficulty.py, tools/build_game.py, tools/gen_ids.py, tests/scenarios]
verify: [rear_attack_busy]
tags: [rules, combat, thief, ds1]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-05T18:00:00Z
---

# Combat: DS1 flank bonus and thief backstab from behind

**Opened (agent, 2026-12-05):** found by [rules-ds-vs-bg2-audit](/tasks/rules-ds-vs-bg2-audit.md); see the row in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).

## Sources
- opends `combat-flow.md` section 5: `dir = (distance(attacker,target) + 4) mod 8`; if the target was last struck from that direction, THAC0 -= 2; if the attacker is a thief, in melee, with a weapon whose ITR1 +4 <= 40, THAC0 -= 2 more and backstab: damage x ((thief level - 1) / 4 + 2), at most x5 (local 0x2904).
- GemRB: backstab needs invisibility unless the "always backstab" option or opcode is set; the multipliers come from `backstab.2da`.

## Do
Pick the nearest GemRB form (e.g. `backstab.2da` with DS1's multipliers and GemRB's behind-the-target test standing in for "same direction"); ask the user only if the result changes play a lot. Scenario: a thief attacking from behind gets the DS1 multiplier.

## What the 2e rules say (2026-12-06, for the user's decision)
- Campaign Setting Revised and Expanded (`dark-sun-campaign-setting-revised-and-expanded`) p305, COMBAT MODIFIERS (the core 2e table): "Rear attack +2" to hit; also attacker on higher ground +1, defender invisible -4, off-balance +2, sleeping or held automatic, stunned or prone +4, surprised +1. There is no side ("flank") bonus: facing only has a rear.
- Core 2e (Player's Handbook; from knowledge, not in the library): a rear attack also ignores the defender's shield and Dexterity AC bonus. Thief backstab: from behind on an unaware target, +4 to hit and damage x2 (levels 1-4), x3 (5-8), x4 (9-12), x5 (13+).
- DS1's rule (+2 from the direction the target was last hit from, thief +2 more and backstab damage with a small weapon) is a computer version of the rear attack; GemRB has neither the rear bonus nor a backstab without invisibility.

## Decision (user, 2026-12-06)
Implement the 2e rear attack: +2 to hit from behind, and the attack ignores the defender's shield. The defender keeps its Dexterity AC bonus (see the Player's Handbook check below: only a backstab removes it). Decide "behind" from the defender's facing (not DS1's last-hit direction, unless the facing route cannot work; then say why).
Backstab is split off: deciding "unaware" needs a sneak mode, and Hide in Shadows / Move Silently are Athasian thief skills, so BG's stealth mode comes in as [thief-stealth-mode](/tasks/thief-stealth-mode.md). This task does not do backstab.

## Checked in the Player's Handbook (`tsr-2101-player-s-handbook`) (2026-12-06)
- p181, combat modifiers: "Rear attack +2".
- p156, Shields: "A shield is useful only to protect the front and flanks of the user. Attacks from the rear or rear flanks cannot be blocked by a shield (exception: a shield slung across the back does help defend against rear attacks)." So "behind" is the rear and rear flanks; the side (flank) still gets the shield.
- The Dexterity bonus is lost only to a backstab (p87), not to every rear attack: the earlier "and its Dexterity AC bonus" (written from memory) was wrong and is corrected above.

## Needs the user: stock GemRB cannot do the rear attack (2026-12-08)
The facing route needs an engine change, which the port cannot ship its own GemRB: players run a released one. Checked in GemRB `ship` (`gemrb/core/Scriptable/Actor.cpp`):
- `Actor::GetToHit` (line 7004) adds dual-wield, ability, armour-proficiency, style, ranged-target +4, unarmed, racial-enemy, `tohit_vs_creature` and `IE_HITBONUS` terms. Nothing depends on where the attacker stands.
- `Actor::GetDefense` (line 7129) drops the armour and shield AC only for `WEAPON_BYPASS` (and the Dexterity bonus only to an invisible backstabber). Nothing depends on facing.
- `Actor::IsBehind` (line 10857) is the facing test wanted here: the target's orientation is within 2 steps of the attacker-to-target direction, 5 of 16 directions, about 112 degrees. That matches PHB p156's rear and rear flanks. But it is only called for backstab (lines 9627, 9697).
- Data cannot stand in. No effect opcode gives to-hit or AC by relative position. Scripts can read the defender's facing (`IsRotation`, [gemrb-facts](/engine/gemrb-facts.md)) but not the attacker's angle to it (object rectangles are absolute area boxes). A script bonus would last a round, not one attack, and could not skip only the shield for one attacker. Player-ordered attacks run no deciding script at all.
- DS1's own "last hit from" rule has the same problem: GemRB keeps no "last struck from" direction for a to-hit term either.

Options:
1. **Upstream PR** (recommended if the rule matters): an optional 2e rear-attack rule in GemRB's `GetToHit`/`GetDefense` using `IsBehind`: +2 to hit, the shield AC ignored, switched on by a game-type flag (e.g. a `gemrb.ini`/feature flag, off for the BG/IWD games). It needs a GemRB release before players get it. This means two tasks per the upstream workflow: the work task and the `-submit` task.
2. **Drop it**: keep GemRB's rule (no rear bonus) and record it in the decisions row as a GemRB-way difference. Play effect is small: +2 to hit and a shield's 1 AC, only when a fighter gets behind a target.

## Decision (user, 2026-12-08): no upstream PR; "busy" stands in for "behind"
No upstream PR: five games shipped without a rear rule, so it is not worth a GemRB release. Instead, count an attack as a rear attack when **the target is attacking someone other than the attacker** (it is busy with someone else). Facing is not used.

Route to try (stock GemRB, data and scripts only):
- Scripts can name a creature's target: `LastTargetedBy(X)` is X's own attack target (`objects.MyTarget`, `GameScript/Objects.cpp:370`), `LastAttackerOf(X)` who last attacked X. So "my target's target is not me" may be expressible from the attacker's side (e.g. a chain like `LastTargetedBy(LastTargetedBy(Myself))` compared against `Myself`; find a trigger that compares two objects, or invert the test from the defender's side).
- Bonus: a short spell (+2 to hit, `IE_HITBONUS`, lasting until the next check) applied while the condition holds. A round-long bonus on an attacker that only fights one target is the same as a per-attack one.
- The shield part likely cannot be done per attacker (no opcode ignores only the shield, for only one attacker). If not, settle for +2 to hit, or fold the shield into a larger to-hit bonus; say which, with numbers.
- Player-ordered attacks: check whether the party's AI script runs while a PC attacks (it must, for the bonus to reach the party); if it does not, say so and whether a global or area script can apply it instead.
- Monsters: their combat scripts (the DS1 AI and DSCOMBAT ports) need the same check, or one shared include.

If the condition cannot be written in stock GemRB scripts, put the task back to `needs-user` with the exact gap; do not fall back to an upstream PR.
Scenario: two party members fight one monster; the one the monster is not attacking gets +2 to hit (read from the hit roll log), the one it attacks does not.

## Backstab-immune enemies (user, 2026-12-08)
Some enemies are immune to backstab (e.g. 2e "no discernible back" or amorphous creatures); the list per DS1/DS2 creature comes from [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md). A creature with no back has no rear either, so the busy-target bonus must skip them too: key the check on the same marker GemRB uses for backstab immunity (opcode `0x124 Protection:Backstab` on the CRE, if that is how the immunities task applies it), so both rules read one source. Scenario: the bonus is not given against a backstab-immune creature.

## Result (2026-12-08): done
**Result:** +2 to hit for an attacker whose target is attacking someone else, none against a backstab-immune target; the shield part is not done. Scenario `rear_attack_busy` passes (6 of 6 runs in a row); `--prove`: main's game FAIL, this build PASS.

- The busy test: T = `LastTargetedBy(attacker)`, X = `LastTargetedBy(T)`; both exist and live, T's stat 175 (IE_DISABLEBACKSTAB, opcode 0x124) is 0, X is not the attacker. `tools/rearattack.py` holds the rule.
- **Party** (`gemrb/GUIScripts/darksun/DSRearAttack.py`, installed from `Game.py`): a 0.5 s GUIScript timer runs the test per PC through `GemRB.EvaluateString` and applies or removes a ToHitModifier +2 effect (source `DSREAR`). "X is not PCn" is `!IsPlayerNumber(X,n)`, newly in trigger.ids (0x40E9, `tools/gen_ids.py`). Not a party script: a block that matches while a PC is busy calls `Stop()` and would drop the player's attack order (`GameScript.cpp:1919`).
- **Monsters and allies**: the first block of DSDIFF (race-slot script of every non-party creature, `tools/difficulty.py`), every 3 s: "X is not me" is `!Range(X,0)`; it removes the old bonus (DSREAR0.SPL, opcode 321) and applies DSREAR.SPL (opcode 54 +2, 4 s), so it never stacks. Not DSCOMBAT: Chaero's own object script (override slot) ends his pass before the default slot, and he never got it there.
- **Player-ordered attacks** get the bonus (the Python route needs no script pass). A creature's `LastTarget` is set only when it swings (`GSUtils.cpp:1620`) and cleared by any `Stop()` (`Scriptable.cpp:465`), so the bonus starts with the first swing at T, and a DSDIFF firing re-targets through DSCOMBAT's attack block.
- **Shield not ignored** (the second half of the 2e rule): no opcode drops only the shield AC for one attacker; settled for +2 to hit, as the decision allowed.
- **Backstab immunity**: keyed on stat 175, which opcode 0x124 sets; [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md) must apply backstab immunity with that opcode for both rules to read one source.
- Facts added to `gemrb-facts.md` (a matching block cancels the current action; no two-object trigger, `Range(O,0)` and `IsPlayerNumber` as stand-ins). Row updated in [Dark Sun way or GemRB way](/decisions/ds-vs-gemrb.md).
- Follow-up: [navo-hit-star-spl](/tasks/navo-hit-star-spl.md) (an old `'*.spl'` lookup on Navo's hits, seen in this scenario, also on main).
