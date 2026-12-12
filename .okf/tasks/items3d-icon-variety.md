---
type: task
title: 'Art 3D: tell apart items that share a gear model'
description: 'Every DS1 sword (or mace, or helm) now shows one rendered icon; give unique and magic items a look of their own so they stay recognisable in the inventory.'
status: draft
task_state: proposed
parent: items3d-icons
priority: 9
size: M
depends_on: [/tasks/items3d-icons.md]
touches: [tools/blender/, art/items3d/, tools/items.py]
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
