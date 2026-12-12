---
type: task
title: 'Art 3D: rendered item icons for DS2 items'
description: 'Give DS2 items of a modelled type the art/items3d renders (inventory and ground icons), as DS1 has since items3d-icons.'
status: draft
task_state: proposed
parent: items3d-icons
priority: 8
size: S
depends_on: [/tasks/items3d-icons.md]
touches: [tools/items.py, tests/scenarios/]
tags: [art, items, ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:30:00Z
---

# Art 3D: rendered item icons for DS2 items

**Why:** items3d-icons switched only DS1 (its scope); `items.convert` skips `gear_look` when `game.ds2`. DS2 figures carry the same gear overlays (spear `SP` exists only in DS2), so its inventory still shows DS sprites next to rendered figures.

## Do
- Drop the `ds2` guard in `items.convert` (the `gear_look` and `kept` lines), check DS2's type mapping (DS2BaseType) picks the right models, and pass a report path from `build_ds2.py`.
- A DS2 scenario like `items3d_icons` (a spear, a sword, a shield), with `--prove`.

## Done when
DS2 modelled items show the renders in the inventory and on the ground, and the gate passes for DS2.
