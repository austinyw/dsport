---
type: task
title: 'Art: four-armed thri-kreen concept sheet through a pose ControlNet'
description: 'SDXL base draws the thri-kreen with two arms whatever the prompt says; condition it on a four-armed A-pose blockout (Blender, headless) through the union ControlNet to get a usable front/side/back sheet.'
status: draft
task_state: done
priority: 7
size: M
parent: art-concept-sheets
depends_on: [/tasks/art-concept-sheets.md]
touches: [art/concept, tools/blender]
tags: [art, sprites]
verify_none: art tooling only (a Blender blockout script and the ComfyUI graph builder); no game data or scenario changes, checked by the graph dry run in Progress
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:00:00Z
---

# Art: four-armed thri-kreen concept sheet through a pose ControlNet

## Why
In [art-concept-sheets](/tasks/art-concept-sheets.md) all three seeds gave the thri-kreen two arms despite "exactly four arms (two upper arms and two lower arms)" in the prompt; the thri-kreen is the figure the concept sheets are mostly for (anatomy for [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md)).

## Do
- Render a grey four-armed, two-legged A-pose blockout (capsules are enough) from front, side and back side by side, headless as the other `tools/blender/` scripts do.
- Feed it to the spec's union ControlNet (`controlnet-union-sdxl-1.0`, type `depth` or `canny`, strength about 0.6-0.8) with the `thrikreen` prompt of `art/concept/make_sheets.py`; extend that script with an optional control image rather than a new one.
- Try the 3 seeds; save to `work/review/art-concept-sheets/` as before.

## Done when
A sheet with four arms in all three views exists, or the record says which strengths failed and why.

## Progress (2026-12-12, worker)
- **Blockout done:** `tools/blender/kreen_blockout.py` (headless, `blender.exe --background --factory-startup --python tools/blender/kreen_blockout.py -- OUTDIR`, 2 s) renders a capsule thri-kreen (four arms: upper ones 45 degrees down and a little forward, lower ones steeper and a little back, so the four stay apart side-on; digitigrade legs, hanging abdomen, wedge head, eyes, mandibles, antennae) front / side (facing left) / back at 1344x768. Outputs, in the main checkout's `work/review/art-concept-sheets/control/`: `kreen_blockout_depth.png` (near white on black, Raw view transform, for union type `depth`) and `kreen_blockout_shade.png` (grey Workbench on light grey, for type `canny`, which ComfyUI's Canny node edges first). Checked by eye: four arms visible in all three views. No gythka in the blockout (the prompt still asks for one).
- **Script done:** `art/concept/make_sheets.py OUTDIR thrikreen --control PNG --cn-type depth|canny --strengths 0.6,0.7,0.8` uploads the control image and writes `NAME_TYPE<strength>_SEED.png` + `.json` per strength and seed; `tools/art_style.graph()` takes `control=` (a hint image for txt2img, Canny when the job says `controlnet_preprocess: canny`). Dry run with the server stubbed: the graph without `--control` is identical to the recorded `thrikreen_18071995.json`; the control graphs wire `LoadImage -> Canny -> SetUnionControlNetType(canny/lineart/anime_lineart/mlsd) -> ControlNetApplyAdvanced` at the given strengths.
- **Not run:** ComfyUI was down and the worker may not start it (auto mode denied the background server launch; pitfalls.md). No sheet exists yet.

## Open questions (user)
1. Start ComfyUI (`run_nvidia_gpu.bat`) and either run the two commands below yourself (about 7 s a sheet, 18 sheets) or promote [art-concept-thrikreen-four-arms-run](/tasks/art-concept-thrikreen-four-arms-run.md) for a worker while it is up:
   - `.venv/Scripts/python.exe art/concept/make_sheets.py work/review/art-concept-sheets thrikreen --control work/review/art-concept-sheets/control/kreen_blockout_depth.png --cn-type depth --strengths 0.6,0.7,0.8`
   - `.venv/Scripts/python.exe art/concept/make_sheets.py work/review/art-concept-sheets thrikreen --control work/review/art-concept-sheets/control/kreen_blockout_shade.png --cn-type canny --strengths 0.6,0.7,0.8`

## User answer (2026-12-12)
ComfyUI is up (`art_style.py --check` passes); the 18 sheets go to [art-concept-thrikreen-four-arms-run](/tasks/art-concept-thrikreen-four-arms-run.md).
