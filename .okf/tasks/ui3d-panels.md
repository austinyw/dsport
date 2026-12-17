---
type: task
title: 'Art 3D: redraw the UI panels and buttons as rendered stone, paper and bone'
description: 'Render the UI art (stone panels and buttons, paper and bone frames) from 3D materials in Blender at DS''s layouts and sizes, so the UI matches the 3D areas; both games.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/area3d-kit.md]
touches: [tools/blender/, art/, tools/dialogui.py, tools/uimixui.py, tools/startui.py, tools/loadui.py]
tags: [art, ui, blender]
verify: [ui_mix_art, start_menu, store_window, options_display, big_dialog, ds2_money_debt_repay]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T12:00:00Z
---

# Art 3D: redraw the UI panels and buttons as rendered stone, paper and bone

**Opened (user, 2026-12-11):** the user's answer to [ui-art-route](/tasks/ui-art-route.md): option 2, the UI is redrawn as rendered 3D materials to match the 3D areas.

## Do
- Blender runs headless, no Blender MCP or kiln (see [area3d-pilot](/tasks/area3d-pilot.md)).
- List the UI art the builds use (`dialogui.PANELS`/`BUTTONS`, the UI-mix panels, start and load screens; DS1 BMP 3007/5016/13001/13007, DS2 12003/19003; see [ds2-ui-art-rules](/tasks/ds2-ui-art-rules.md)) with each one's size and slices.
- Model each as a flat slab (stone with bevels and cracks, paper, bone) using the [area3d-kit](/tasks/area3d-kit.md) materials, lit from the upper left (`art/style.json`), rendered straight on at the final 3x size, so nine-slicing and button states still fit.
- Commit the renders under `art/`, have the UI tools use them in place of the DS BMPs, and shoot the dialog panel, an inventory and the start menu before and after, in both games.

## Done when
The user approves the shots, both builds use the renders, and both gates pass.

## Progress (claude, 2026-12-12)
- **UI art the builds use** (DS px; all rendered at 3x into `art/ui3d/<ds1|ds2>/<id>.png`): panel 3007 / DS2 12003 rows 0-57, 320x58, nine-sliced rim 8 (`DSP*`, `DSPD*`, `DSUS*`, `dsoptwin`, the store's panes); button 5016 / DS2 19003, 98x32, rim 8 (`DSSTBTN`, `DSSTART`, `DSDLGBTN`); store frame 13001, 320x200, rim 12 at 2x (`storewin`); paper 15001 110x67 (`DSPAP*` 12 px rims), 15000 111x87 (`DSPAPI`, 86 rows in DS2), scroll 17000 189x117 (`DSSCROL`); bone frame 13008 137x85 (`DSBON*` per-game rims/boxes, `DSBONE`). Not redrawn: 13007 (slot and scroll-bar art: storeui cuts its raw pixels), 12001 (DS2 note sheet), 10001 (title bar), the portrait frame, loadui (DS2 load screens are pictures, not panels) and the title cards.
- **How** (`tools/ui3d.py`, `tools/blender/ui_render.py`): no hand-built meshes; each piece is a flat plane under an area3d-kit material (`mat_rock_mauve` pattern for stone, `mat_salt_flat` grain for paper, `mat_bone` for bone) recoloured to the piece's own dark/mid/light (5-15/45-55/85-95 % luminance of DS's pixels) and mixed 50-70 % with DS's colours, bumped by a relief map (DS's outline bevelled, DS's shading as height), alpha = DS's outline, sun from the upper left, orthographic straight down at exactly 3x. So every slice, rim and slot box sits where DS drew it. EEVEE, all 7 pieces of a game in a few seconds. Rebuild: `ui3d.py all "<DS1 or DS2 dir>"`.
- **Use**: `ui3d.swap(res, bmp, im)` returns the render only when it is exactly 3x the piece the tool cut (else DS's pixels stay, with a printed note); `dialogui.nine_slice` and `frames` resample a render (Lanczos) to their own scale instead of 3x nearest. Before/after of every output: 46 files change per game, none changes size (`work/review/ui3d-panels/pieces_ds1.png`, `pieces_ds2.png` from `ui3d.py sheet`).
- **Seams** (fixed before review): wide windows repeated the 912 px centre with a visible brightness step (DS2 dialog shot). Each panel now also gets a stone field `art/ui3d/<game>/<id>F.jpg` (2600x1140, same material in the panel's mean centre colour, no relief) that `nine_slice` pastes as the whole centre; rims of a render tile mirrored, and a render ignores `CENTRE_ROWS`/`RIM_ROWS` (mirroring has no shading step). Mirror-tiling the centre was tried first: it showed kaleidoscope lines.
- **Shots** (`tests/scenarios/pilot/ui3d_shots.json`, `ui3d_shots_ds2.json`: start menu, inventory, dialog): `work/review/ui3d-panels/before/` (main's Stage A) and `after/` (this branch), plus the piece sheets `pieces_ds1.png` / `pieces_ds2.png` (every changed output, DS left, render right). Gate: `session.py gate ui3d-panels --build` passed for DS1 and DS2 (2026-12-12).

## Open questions (needs-user, 2026-12-12)
1. Do the renders read as the 3D look you want (`work/review/ui3d-panels/before/` vs `after/`, `pieces_ds1.png`, `pieces_ds2.png`)? They keep DS's layout and hue exactly (DS's colours mixed 50-70 % into the material), so they look like DS's art lit and re-textured rather than new art. Options: (a) approve as is; (b) less DS colour (`ui_render.KINDS` mix, e.g. 0.3) for a more "material" look; (c) stronger bevels/cracks on stone (more relief).
2. The bone frame's slot grid and grey fill take the bone material too (one material per piece). OK, or should the fill be stone (a second material masked by DS's grey)?
3. The after-shots in `work/review/ui3d-panels/after/` come from the gated builds (with the stone field); re-shoot any time with `harness.py tests/scenarios/pilot/ui3d_shots.json` (and `ui3d_shots_ds2.json`).

## User answer (2026-12-12)
Approved as is ("looks good"): the renders keep DS's colour mix, and the bone frame's grid and fill stay bone. The builds already use them (merged in `a7f0770e`, `4491609a`).
