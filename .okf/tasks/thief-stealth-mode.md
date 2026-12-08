---
type: task
title: 'Thieves: BG-style stealth mode (Hide in Shadows / Move Silently), so backstab has an "unaware" target'
description: '2e backstab needs a target that is unaware of the thief. Athasian thieves have Move Silently and Hide in Shadows (Campaign Setting p167), which is what BG''s stealth mode uses; GemRB already backstabs from that hidden state. Bring the stealth action to the darksun action bar.'
status: draft
task_state: open
priority: 4
size: M
depends_on: []
touches: [gemrb/GUIScripts/darksun, gemrb/override, tests/scenarios]
tags: [rules, combat, thief, ds1, ui]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T02:00:00Z
---

# Thieves: BG-style stealth mode, so backstab has an "unaware" target

**Opened (user decision, 2026-12-06):** split from [combat-flank-backstab](/tasks/combat-flank-backstab.md). The user: deciding "unaware" is hard without a sneak mode; BG has one, so bring it in if it is part of the rules. It is.

## Rules
- 2e backstab (Player's Handbook, not in the library): from behind on a target unaware of the thief, +4 to hit, damage x2 (levels 1-4), x3 (5-8), x4 (9-12), x5 (13+).
- Athas uses the Player's Handbook thief skills with its own tables: Campaign Setting Revised and Expanded p167, TABLE XIX: base Move silently 10%, Hide in shadows 5% (racial and Dexterity adjustments on the same page, Tables XX-XXI). Thief skills are already stats in the port ([skill-checks](/decisions/skill-checks.md)).
- BG's stealth mode rolls these two skills to hide; GemRB treats a hidden attacker like an invisible one for backstab. That is the 2e "unaware" condition in CRPG form.

## Do
- Find what the darksun action bar offers a thief today and how BG2's GUIScripts add the stealth action (`ACT_STEALTH`, hide check by `STAT_HIDEINSHADOWS` / `STAT_STEALTH`); bring it to darksun with the port's thief skill values.
- Check that GemRB's backstab from the hidden state uses the 2e multipliers above (the port's backstab table), and that breaking stealth by attacking works as in BG.
- Scenario: a thief hides, attacks from behind, the hit is a backstab with the right multiplier; a non-hidden attack is not.
- Backstab-immune enemies (user, 2026-12-08): some creatures cannot be backstabbed; the list comes from [monster-immunities-from-pdfs](/tasks/monster-immunities-from-pdfs.md), applied as GemRB's `0x124 Protection:Backstab`. Scenario: a hidden thief's attack on such a creature is a normal hit, not a backstab.

## Done when
A thief can enter stealth from the action bar, a backstab from it deals the 2e multiplier, a scenario proves both, and the full DS1 suite passes.

## Checked in the Player's Handbook (`tsr-2101-player-s-handbook`) (2026-12-06)
- p87: backstab needs the thief "behind his victim and the victim must be unaware that the thief intends to attack him. If an enemy sees the thief, hears him approach from a blind side, or is warned by another, he is not caught unaware" (the rear attack bonus still applies then). A backstab gets "+4 modifier for rear attack and negate the target's shield and Dexterity bonuses".
- p87-88: the multiplier applies to the weapon's damage before Strength and magic bonuses; only to the first attack; the victim must be generally humanoid with a definable back, and reachable.
- Table 30 (p88): levels 1-4 x2, 5-8 x3, 9-12 x4, 13+ x5. Check the port's backstab table and GemRB's backstab rules against all of these.
