---
type: task
title: 'Rendered sprites: paint the figure views in ComfyUI and render them'
description: 'With ComfyUI up, paint the human and thri-kreen views from sprite3d-sd-textures with SDXL (depth ControlNet + IP-Adapter), make the detail maps, render the stance set with --paint and make the clean vs painted review sheets.'
status: draft
task_state: done
priority: 7
size: S
parent: sprite3d-sd-textures
depends_on: [/tasks/sprite3d-sd-textures.md]
touches: []
verify_none: 'no repo file changed besides task files: the work is SDXL paints, renders and review sheets under work/ (outside git); --paint stays off by default, so the game is unchanged'
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T00:00:00Z
---

# Rendered sprites: paint the figure views in ComfyUI and render them

## Why
[sprite3d-sd-textures](/tasks/sprite3d-sd-textures.md) built the whole chain (views, hints, detail maps, `render_sprites.py --paint`) and checked it with a stand-in paint, but a worker cannot start ComfyUI (pitfalls.md), so no view was painted by SDXL.

## Do
- Only with ComfyUI already up (`tools/art_style.py --check` passes); if it is down, set needs-user at once.
- For `mpfb` and `thrikreen` (views already in `D:\Downloads\gemrb\dsport\work\paint\<body>\`; remake with `paint_views.py` if missing), run `sprite3d_paint.py paint <dir> --subject "..."` (human: "a desert warrior in a worn cloth tunic, leather belt and boots"; thri-kreen: "a four-armed insect warrior with ochre chitin and leather straps"), then `detail` and `sheet`. Look at the sheet: does each painted view follow the depth hint (the figure's outline), and do the four views agree roughly (SDXL paints each view on its own)? If the outline drifts, raise `controlnet_strength` in `art/style.json` jobs.texture.
- Render the stance set (`render_sprites.py ... --gear none --paint <dir>`) and the review sheets with `tools/grime_review.py` into `work/review/sprite3d-sd-textures/`, as the parent did with the stand-in.

## Done when
Painted sheets for both figures are in `work/review/sprite3d-sd-textures/` and [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md) is promoted for the user to judge them.

## Notes (2026-12-12)
- **Paint**: ComfyUI was up (`art_style.py --check` passed). `sprite3d_paint.py paint` took about 25 s per view (the first 118 s, model load); `detail` and `sheet` ran as is. The SDXL paints replaced the stand-in's `paint_*.png` / `detail_*.png` in `work/paint/<body>/`; the stand-in renders stay in `work/paint/frames_<body>_paint/`.
- **Outline**: inside the figure every view follows its depth hint (limbs, head, belt line and the thri-kreen's abdomen land on the hint). SDXL adds things outside the figure (a dry plant behind the human's shoulder in front and back views; wings and extra legs on the thri-kreen's right and left views). `detail` sets everything outside the figure to 0.5, so these never reach the sprite. `controlnet_strength` was left unchanged.
- **Agreement between views**: weak, as expected. The human is bare-chested with grey leggings in front and back, wears a tank top over bare legs from the left, and has greaves and a kilt from the right; the thri-kreen front is strapped rust chitin and the back has a round shell plate. Only luminance per role region is kept, so this shows up only where facing weights blend two views (the flanks).
- **Renders** (`render_sprites.py -- work/paint/frames_<body>_sdxl --body mpfb|thrikreen --seq stand,walk,attack,cast,hit,die --gear none --paint work/paint/<body>`), compared with the parent's clean renders over every frame and direction: lit pixels differing by more than 8 levels, human 15.67% (stand-in 10.18%), thri-kreen 23.15% (stand-in 25.51%). The role (`_id`) pass differs in 0.51% and 0.00% (stand-in 0.27% and 0.00%; the parent measured about 0.3% between two identical runs), so the clown regions are unchanged.
- **At game zoom** the SDXL wear reads as a little more mottling on the human's tunic and trousers than the stand-in, and is hard to tell from clean on the thri-kreen. The judge task covers whether that is enough.

## Result
Done: both figures painted by SDXL and rendered with `--paint`. The sheets are in `D:\Downloads\gemrb\dsport\work\review\sprite3d-sd-textures\`: `<body>_views_sdxl.png` (hint, paint and detail per view), `<body>_clean_standin_sdxl.png` (rows clean, stand-in, SDXL; stand S, SW, E and walk SE on D1RG02 at 3016,2502, 2x) and `<body>_sdxl_stances.png` (clean and SDXL rows, one frame each of stand, walk, attack, cast, hit and die). [sprite3d-sd-textures-judge](/tasks/sprite3d-sd-textures-judge.md) (needs-user) now lists them.
