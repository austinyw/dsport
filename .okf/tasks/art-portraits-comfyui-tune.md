---
type: task
title: 'Art: tune ComfyUI SDXL portrait pipeline (border crop, ESRGAN pre-upscale, CN end_percent)'
description: 'Fix blurry airbrushed trial outputs in art_portraits.py by cropping the 8px DSO stone border, pre-upscaling with RealESRGAN_x4plus.pth, raising denoise to 0.68, releasing ControlNet at 55% (controlnet_end), and cropping wide style refs to 512x512 brushwork patches.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/art-portraits-comfyui.md]
touches: [art/style.json, tools/art_style.py, tools/art_portraits.py]
verify_none: 'dev art ComfyUI batch tool and style.json outside game builds'
tags: [art, portraits, comfyui]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T18:00:00Z
---

# Art: tune ComfyUI SDXL portrait pipeline

## Result
Tuned `art/style.json`, `tools/art_style.py` (`controlnet_end`), and `tools/art_portraits.py` (8px DSO border auto-crop, Real-ESRGAN x4plus pre-upscale, `denoise=0.68`, `cfg=5.5`, `cn=0.35` ending at `55%`, and close-up `512x512` brushwork crop for wide style refs). Visually verified on DSO `00001` and `00012`.
