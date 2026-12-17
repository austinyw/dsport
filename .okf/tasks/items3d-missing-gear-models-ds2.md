---
type: task
title: 'Art 3D: gear models for the javelin, darts, net, rock, Lotulis and the scourge Life Stealer (DS2)'
description: 'These DS2 weapons have no gear model, so they keep the small DS sprite and, in hand, show nothing or borrow a halberd or sword.'
status: draft
task_state: proposed
parent: items-type-by-base-row
priority: 9
size: M
depends_on: [/tasks/items-type-by-base-row.md, /tasks/items3d-missing-gear-models.md]
touches: [tools/blender/render_items.py, tools/blender/render_sprites.py, art/items3d/, tools/items.py]
tags: [art, items, blender, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Art 3D: gear models for the javelin, darts, net, rock, Lotulis and the scourge Life Stealer (DS2)

**Why:** [items-type-by-base-row](/tasks/items-type-by-base-row.md) took the wrong renders (bow, chatkcha, shortsword) off these items and put them in `items.NO_MODEL`. They are not in the list the user approved for [items3d-missing-gear-models](/tasks/items3d-missing-gear-models.md). In hand the javelin, darts, net and rock show nothing, the Lotulis a halberd and Life Stealer a sword.

## Do
- A gear model and renders for each: Javelin (DI00702, DI00748, DI30023), Darts (DI00703, DI00732, DI00790, DI00791), Net (DI00708, DI00735), Rock (DI08500), Lotulis (DI00600, DI00637, DI00652), Life Stealer (DI00682).
- They share the type DART (or POLEARM, BGSWORD) with other models, so the overlay code must come from the item, not only from `ANIM_CODE[type]`.
- Take each name out of `items.NO_MODEL` / `NO_OVERLAY`.

## Done when
Each item shows a render of its own object in the inventory and in hand, `ds2_items_base_row_type` is updated, and the gate passes.
