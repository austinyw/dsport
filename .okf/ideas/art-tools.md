---
type: idea
title: 'Tools for basic art from DS1'
description: 'Which tools exist to make basic art from DS1, and does anything need installing? Answered; the choice waits for Phase 6.'
status: draft
idea_state: needs-user
tasks: [/tasks/phase-6-art.md, /tasks/art-painted-comfyui-install.md, /tasks/art-style-spec.md, /tasks/sprite3d-kiln-install.md]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: features-md
    resource: git:77ea09f:FEATURES.md
    title: 'FEATURES.md (removed; ideas moved here)'
---

# Tools for basic art from DS1

Question from the user: which tools exist to create basic art models from DS1; is anything to install?

Answer (2026-11-24): today the port uses only Python with Pillow and numpy (in `.venv`): DS sprites and tiles are decoded (`tools/dsimg.py`) and upscaled 3x nearest-neighbour; nothing else is installed. Options, each needing the user's OK before installing: pixel-art scalers (xBRZ/hqx, small Python packages, CPU only); AI upscalers (Real-ESRGAN and similar: a large download, best with a GPU); 3D or paint tools (Blender, Aseprite) only if new art is drawn by hand. Decide when Phase 6 starts.

## Tasks
- [Phase 6: new art](/tasks/phase-6-art.md)
- [art-upscale-trial](/tasks/art-upscale-trial.md): done 2026-12-11. `tools/art_upscale.py` writes side-by-side sheets (nearest, bicubic, lanczos, scale3x, scale3x+smooth, SDXL for areas) to the main checkout's `build/art-trial/`. Scale3x wins on icons and UI; portraits need more than a free scaler (an ESRGAN model in ComfyUI is the next candidate); areas barely change. The pick ([art-upscale-choice](/tasks/art-upscale-choice.md), user, 2026-12-11; `art/style.json` `upscale`): xBRZ (`xbrz.py` in `.venv`) for icons, UI and sprites; Real-ESRGAN x4plus (ComfyUI `upscale_models`) for portraits, each reviewed; areas stay nearest until the painted route.
- [art-areas-rescale](/tasks/art-areas-rescale.md)
- [art-portraits-icons-rescale](/tasks/art-portraits-icons-rescale.md)

## Route: rebuild in 3D (user, 2026-12-11)
After the upscale sheets (every scaler, ESRGAN and an SDXL repaint) the user found all results poor and chose to rebuild the art in 3D with Blender, rendered at the figures' camera and light (`art/style.json`) and committed (players never run Blender). Areas: [area3d-kit](/tasks/area3d-kit.md), [area3d-pilot](/tasks/area3d-pilot.md) (the D1RG02 canyon), [area3d-from-layout](/tasks/area3d-from-layout.md). Items: [items3d-icons](/tasks/items3d-icons.md). Portraits: [portraits3d](/tasks/portraits3d.md). UI: redrawn as rendered 3D materials too (user, 2026-12-11, [ui-art-route](/tasks/ui-art-route.md)): [ui3d-panels](/tasks/ui3d-panels.md). Rejected: art-areas-rescale, art-portraits-icons-rescale, art-painted-reimagine. SDXL (ComfyUI) stays for concept sheets and painted textures; xBRZ and the ESRGAN models stay installed but unused. The Blender MCP and blender-kiln stay switched off: the 3D tasks run Blender headless from scripts in `tools/blender/` (user, 2026-12-11, area3d-kit; kiln only for sprite3d-kiln-trial).

Area kit (area3d-kit, 2026-12-11): `art/area3d/kit.blend`, built headless by `tools/blender/area_kit.py` (no Blender MCP or kiln needed, user's choice: `blender.exe --background --factory-startup --python tools/blender/area_kit.py -- art/area3d/kit.blend [sheet.png]`). 17 terrain materials (`mat_<class>`, with colours measured from one patch of each surface in the merged DS1 area PNGs), 5 prop materials, and 11 props (`prop_<class>`, origin at the foot), all procedural (nothing downloaded, so no licence to track) and marked as assets. Terrain classes found by surveying all 32 DS1 areas: sand (ochre mesa tops, gold patches, red D1RG07/08), salt flat (lavender, D1RG02-05), pale wind-carved flats (D1RG09-14), mauve rock outcrops, cliff face (strata, the south faces), obsidian and lava crust (D1RG06/1B), packed earth (caves), farm soil (D1RG26), flagstones (blue D1RG0D, green D1RG2C/2D, grey D1RG27), mudbrick and red brick walls, oasis water. The brick/flag pattern reads (x, y) on faces up and (x + y, z) on walls, so courses run level. `lava_crust` is a guess at what D1RG06/1B's orange ground is (orange with bright flecks); not checked against the game's text.

## Painted art and image-to-model (user, 2026-12-08)
Local ComfyUI + SDXL img2img (ControlNet, IP-Adapter) for painted areas, chosen for consistency over cloud editors; the user installs it. The same install serves the figures: concept sheets, image-to-3D meshes and painted textures; blender-kiln is trialled as a second image-to-model route.
- [art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md), [art-style-spec](/tasks/art-style-spec.md), [art-concept-sheets](/tasks/art-concept-sheets.md)
- [sprite3d-kiln-install](/tasks/sprite3d-kiln-install.md), [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md), [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md), [sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md)
- **Style spec** (art-style-spec, 2026-12-11): `art/style.json` holds what every art job shares: light (upper left), camera (areas keep DS's south view, figures `render_sprites.py`'s 50 degrees / 60 px/m / 1.1 stretch), the Athas palette, the IP-Adapter style references, models, prompt, seed and sampler, with per-job overrides (`area`, `concept`, `texture`). `tools/art_style.py` loads it (`job(kind)`), checks the install (`--check`), builds the ComfyUI graph and runs it over the HTTP API (`--trial`); the batch scripts of the tasks above import it. Style references: `tools/art_refs.py` crops BG1/BG2/IWD/PST area tiles from the installed games into `D:\Downloads\gemrb\art-refs\` (outside the repo; never committed, shipped or trained on). The installed ControlNet union model has no tile mode (that needs the ProMax file), so area jobs hold the layout with Canny edges.
- Ready-made instead: [art-free-assets-survey](/tasks/art-free-assets-survey.md), free models, rigs and animations (itch.io and others) and their licences; may make the routes above unnecessary.

## Free assets (survey, 2026-12-10)
[Free 3D art assets](/reference/free-art-assets.md). Short answer: free CC0 assets can replace most **animation** (KayKit Character Animations, Quaternius UAL, CMU/100STYLE mocap, retargeted onto MPFB) and the **shapes of most gear** (KayKit, Quaternius weapons), and give CC0 **materials**. They do not replace the **human bodies** (MPFB stays, also CC0) or the **thri-kreen** (no free four-armed mantis man exists; it stays our own model). NC and QAL sources are excluded or need the author's word, since the BAMs ship under CC BY-SA 4.0. Downloads to approve: [art-free-assets-downloads](/tasks/art-free-assets-downloads.md).
