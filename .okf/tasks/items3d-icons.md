---
type: task
title: 'Art 3D: render item icons and ground sprites from the gear models'
description: 'Render inventory icons and ground (dropped) sprites for DS1 items from the Blender gear models, so items match the rendered figures that carry them.'
status: draft
task_state: done
verify: [items3d_icons]
priority: 8
size: M
depends_on: [/tasks/sprite3d-gear-models.md]
touches: [tools/blender/, art/, tools/items.py, tools/build_game.py, tools/buildstamp.py, tools/receipt.py, tools/release/, tests/scenarios/items3d_icons.json]
tags: [art, items, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: render item icons and ground sprites from the gear models

**Opened (user, 2026-12-11):** part of the 3D art route the user chose (see [area3d-pilot](/tasks/area3d-pilot.md)); replaces the upscaled icons of the rejected art-portraits-icons-rescale.

## Do
- Blender runs headless, no Blender MCP or kiln (see [area3d-pilot](/tasks/area3d-pilot.md)).
- Render each gear model ([sprite3d-gear-models](/tasks/sprite3d-gear-models.md)) as a 32x32 inventory icon (three-quarter view, `art/style.json` light) and as a ground sprite at the area camera; items without a model keep their DS icon and get listed.
- Commit the renders under `art/` and have `items.py` use them; a shot of an inventory before and after.

## Done when
The shot is shown to the user, the build uses the renders, and the gate passes.

**Result (2026-12-11): done.** `tools/blender/render_items.py` (headless, ~1 min) renders all 14 `GEAR` models into `art/items3d/` (34 looks: steel/bone/wood for the metal ones, the item's own colours otherwise): a 32x32 three-quarter icon and a ground sprite at the figures' camera (50 degrees, 60 px/m, 1.1 stretch). `render_sprites.gear_object` now builds one model for both scripts (the figures' overlays unchanged in code path). `items.py` (DS1) gives an item of a modelled type `DIX<code><look>` as inventory/description icon and `DIY<code><look>` as ground icon, the look matching the colour `gear_colours` gives its overlay; 61 of 277 ITMs use renders (15 looks), the other 216 keep their DS icon and are listed in `work/ds1/src/todo/item_icons.json` (IE types: misc 121, scrolls 25, amulets 13, rings 11, armour 9, bags 8, bracers 7, legs 7, arrows 4, wands 4, cloaks 3, belts 2, boots 2). `art/items3d` became a build input (buildstamp.INPUTS, receipt, make_release/freeze_installer copy it). Scenario `items3d_icons` (proved: main FAIL, this build PASS) checks the icon resrefs, takes the inventory shot and drops a sword and an axe for the ground shot. Shots for the user: `D:\Downloads\gemrb\dsport\work\review\items3d-icons\` (`inventory_before_after.png`, `ground_after.png`, `renders_sheet.png`). Follow-ups: [items3d-icons-ds2](/tasks/items3d-icons-ds2.md), [items3d-icon-variety](/tasks/items3d-icon-variety.md).

## Finish

### Finish refusal 1 (2026-12-11)

Reason:  of 2026-12-11 23:34:12 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate items3d-icons` in the worktree (after its build), commit, then finish again ds2: the suite receipt of 2026-12-11 23:37:35 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate items3d-icons --ds2` in the worktree (after its build), commit, then finish again verify: items3d_icons is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

### Finish refusal 2 (2026-12-12)

Reason:  of 2026-12-12 02:05:53 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate items3d-icons` in the worktree (after its build), commit, then finish again ds2: the suite receipt of 2026-12-12 03:11:42 is stale (the game, tests or harness changed since): run `& "D:\Downloads\gemrb\dsport\.venv\Scripts\python.exe" tools/harness.py --gate items3d-icons --ds2` in the worktree (after its build), commit, then finish again verify: items3d_icons is in no receipt of ds1, ds2 (a scenario of an untouched game, or misspelt?)

### Merged (2026-12-12, interactive session)
Both refusals were a gate bug, not the work: the branch added `art/items3d/` to the receipt scope (`buildstamp.INPUTS`, `receipt.in_scope`), its receipts were keyed with that scope (`c42d9b05...`), and finish on main keyed the tip with main's scope (`89184343...`). The scope lines went to main first (3dab69c8); main's key of the tip was then `c42d9b05...`, and `session.py finish` merged it with the receipts of 2026-12-12 02:05 (ds1, 19/19) and 03:11 (ds2, 15/15). Cause filed under [gate-lib-runner-run-tools](/tasks/gate-lib-runner-run-tools.md).
