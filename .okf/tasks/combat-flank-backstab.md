---
type: task
title: 'Combat: DS1 flank bonus and thief backstab from behind'
description: 'DS1 gives +2 to hit when an attacker strikes from the direction the target was last hit from; a thief there with a small weapon gets another +2 and backstab damage. GemRB has no flank bonus and backstabs only from invisibility.'
status: draft
task_state: needs-user
priority: 4
size: M
parent: rules-ds-vs-bg2-audit
depends_on: []
touches: [gemrb/override, tests/scenarios]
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
