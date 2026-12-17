---
type: task
title: 'Art 3D: tell apart items that share a gear model'
description: 'Every DS1 sword (or mace, or helm) now shows one rendered icon; give unique and magic items a look of their own so they stay recognisable in the inventory.'
status: draft
task_state: open
parent: items3d-icons
priority: 9
size: M
depends_on: [/tasks/items3d-icons.md]
touches: [tools/blender/render_items.py, art/items3d/, tools/items.py]
tags: [art, items, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:30:00Z
---

# Art 3D: tell apart items that share a gear model

**Why:** items3d-icons renders one icon per gear model and metal colour (15 looks for 61 DS1 items). DS's own sprites told items apart (the blue crystal chatkcha, the red helm, named blades such as Draketooth or Swiftbite); with the renders a +3 great axe looks like any axe, see `work/review/items3d-icons/inventory_before_after.png`. Up to the user whether that matters.

## Do
- Survey which DS1 items are unique or magic (`bonus > 0`, special 6, the named weapons in `items.WEAPON_NAMES`) and what the DS sprite showed (colour, shape).
- Propose per-item looks (a tint or glow for enchanted items, a few extra pieces or materials for the named ones) and render them in `render_items.py`; `items.py` picks the item's look before the type's.

## Done when
The user has chosen which items get their own look, those render and show in the inventory, and the gate passes.

## Survey (2026-12-12)
Sheet: `work/review/items3d-icon-variety/ds_vs_render.png` (each of the 61 rendered DS1 ITMs: DS sprite at 3x, today's render, name, bonus, special, look), data in `survey.json`, made by `survey.py <worktree> <outdir>` in the same folder (main checkout, `work/` is not tracked).
- 61 ITMs share 15 renders. 33 are enchanted or special 6. The named ones: Bloodwrath, Soulcrusher, Terror Blade, Hornblade, Dragonsbane, Swiftbite, Dark Flame, El's Drinker, Draketooth, Cahulaks, Balk's Staff, Dag's Dagger, Blackmace, Phrain's Bow, Seeker, El's Shield, Drake Shield, Helm of Might, Dapartea's Helm, Helm of Contemplation, Parting Staff, Wyvern Hook, Striker, plus the spell items Shillelagh, Flame Blade, Spiritual Hammer.
- What DS draws differs from the renders in **colour**, not just in detail: the chatkcha (both) is a blue crystal (render: grey steel); all 3 helms are red-brown leather/chitin (render: white steel dome); the plain shields are red-brown hide (render: black); Long Sword DI01012, Draketooth and Swiftbite have pale pink bone/obsidian blades (render: steel, only Draketooth gets bone); the clubs and Shillelagh are orange wood.
- Named items with a distinct DS look: Dark Flame (dark blade, purple guard), El's Drinker (dark blade, magenta hilt), Terror Blade (black and red), Flame Blade and Shillelagh (fire orange/yellow), Spiritual Hammer (blue-violet spectral), El's Shield (dark blue disc, green gems), Drake Shield (red scale), Helm of Contemplation (grey visor), Parting Staff (gold rod, blue orb), Swiftbite and +1 Gythka (green guard gems), +2 Bow (purple tip).
- **Wrong model** (not variety, filed as [items3d-wrong-gear-model](/tasks/items3d-wrong-gear-model.md)): Chameleon Gloves and Quicksilver Glove render as maces, the two "pick" items (DI01381/2) and +1 Soulcrusher (an axe sprite) as shortswords, Wyvern Hook (a crossed hook) and Striker (a short rod) as maces, Broken Weapon as a steel mace.

## Proposal (for the user)
Cheapest first; each tier stands alone.
1. **Base colour from the DS sprite** (covers all 61 at once): `items.py` measures the DS sprite's main non-handle colour and `render_items.py` renders the model's metal part in that colour, so the chatkcha is blue, the helms and hides red-brown, the bone blades pink. Adds about 10-20 looks, chosen automatically (no per-item list to keep).
2. **Enchantment glow** for `bonus > 0` (26 ITMs): a soft rim/aura in one colour (or a stronger one at +3/+4), so a +3 Great Axe stands out from an Axe at a glance.
3. **Own look for about 12 named items** (Dark Flame, El's Drinker, Terror Blade, Flame Blade, Shillelagh, Spiritual Hammer, El's Shield, Drake Shield, Helm of Contemplation, Parting Staff, Dragonsbane, Draketooth): a hand-picked material (emissive fire, spectral blue, scale) and at most one extra piece (gems, orb), listed in a per-ITM table in `items.py` that it checks before the type's look.
Recommendation: 1 + 2 now (automatic, about 30 renders), 3 only for the items you name.

## Open questions (needs-user)
- Which tiers (1, 2, 3)? For tier 2, one glow colour or one per enchantment level?
- For tier 3, which named items, and are the DS colours above right for them?
- Should the wrong-model items (gloves, picks, Soulcrusher, Wyvern Hook, Striker) keep their DS sprite until they get a model? Proposed as items3d-wrong-gear-model.

## User answer (2026-12-12)
- Tier 3 only: an own look for the named items listed in the proposal (Dark Flame, El's Drinker, Terror Blade, Flame Blade, Shillelagh, Spiritual Hammer, El's Shield, Drake Shield, Helm of Contemplation, Parting Staff, Dragonsbane, Draketooth), colours from the survey. No tier 1 (sprite base colour) and no tier 2 (enchantment glow).
- The wrong-model items (Chameleon Gloves, Quicksilver Glove, the two picks DI01381/2, +1 Soulcrusher, Wyvern Hook, Striker, Broken Weapon) keep their DS sprite until they get a proper model ([items3d-wrong-gear-model](/tasks/items3d-wrong-gear-model.md)); make `items.py` fall back to the DS sprite for them in this task.
- Back to `open` for the work; done when those render and show in the inventory and the gate passes.
