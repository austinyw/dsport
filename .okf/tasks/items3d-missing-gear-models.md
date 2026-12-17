---
type: task
title: 'Art 3D: gear models for the pick, Wyvern Hook, Striker, gloves and broken weapons'
description: 'These weapons have no model of their own, so they keep the small DS sprite and, in hand, borrow an axe or mace or show nothing.'
status: draft
task_state: proposed
parent: items3d-wrong-gear-model
priority: 9
size: M
depends_on: [/tasks/items3d-wrong-gear-model.md]
touches: [tools/blender/render_items.py, tools/blender/render_sprites.py, art/items3d/, tools/items.py]
tags: [art, items, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-17T00:00:00Z
---

# Art 3D: gear models for the pick, Wyvern Hook, Striker, gloves and broken weapons

**Why:** [items3d-wrong-gear-model](/tasks/items3d-wrong-gear-model.md) put these items back on their DS sprite (`items.NO_MODEL`), which looks coarse beside the rendered icons. In hand the pick shows an axe, the hook and Striker a mace, and the gloves and broken weapon nothing.

## Do
- The user chooses which of them are worth a model (the DS1 picks DI01381/DI01382 and the DS2 Pick DI00628; DI30039 Wyvern Hook; DI30102 Striker; the gloves DI30020/DI30021, DS2 DI00680/DI31211; Broken Weapon DI01210/DI13000, DS2 DI13999).
- For each chosen one: a gear model and renders, and take its name fragment out of `items.NO_MODEL` / `NO_OVERLAY`.

## Done when
Each chosen item shows a render of its own object in the inventory and in hand, `items3d_wrong_gear` is updated, and the gate passes.
