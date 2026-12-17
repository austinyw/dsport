---
type: task
title: 'Art: local Qwen-Image-Edit-2509 turnaround sheet runner and trial'
description: 'Add jobs.turnaround_qwen to art/style.json and tools/art_turnarounds.py to generate 16:9 4-view @dark_fantasy_oil turnaround sheets locally via ComfyUI (Qwen-Image-Edit-2509 FP8) without Nano Banana quota limits, and trial it on DS1 00278 (boulder) and 00384 (human woman).'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/art-portraits-qwen.md]
touches: [art/style.json, tools/art_turnarounds.py]
verify_none: 'dev art ComfyUI turnaround runner and style.json outside game builds'
tags: [art, turnaround, comfyui]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-15T12:14:00Z
---

# Art: local Qwen-Image-Edit-2509 turnaround sheet runner and trial

## Why
Nano Banana (`image-generator`) hit a 131-hour `RESOURCE_EXHAUSTED` quota limit with 406 turnaround tasks remaining. Local ComfyUI already has Qwen-Image-Edit-2509 FP8 + Qwen2.5-VL-7B + Lightning 8-step LoRA installed (`art-portraits-qwen`).

## What was built
- Added `jobs.turnaround_qwen` to `art/style.json` with single-pass and two-stage (`hero` 1024x1024 → `expand` 1344x768) prompts for both characters and props.
- Added `tools/art_turnarounds.py` (`--trial`, `--sprites`, `--kind`, `--subject`, `--mode single|twostage`, `--upscale`, `--out`), with 4x `xbrz` pre-upscaling, automatic `#FC00FC` magenta-placeholder detection, and `contact_sheet.html` output.

## Result
- Done (2026-12-15): trialed on DS1 `00278` (boulder) and `00384` (human woman) into `work/turnaround_trial/`.
- Key findings:
  1. Do **not** pass another character's turnaround sheet as `image2` to Qwen-Image-Edit-2509 (it copies the subject from `image2`). Text-only style conditioning with `image1` = `xbrz`-pre-upscaled sprite strip avoids subject bleed and pixel-block preservation.
  2. `twostage` (`~44–45s` per sheet once warm) beats `single` (`~22s`) dramatically on characters: Stage 1 establishes natural heroic proportions and realistic face/gear, and Stage 2 expands into 4 consistent orthographic views (`Front | 3/4 | Left Profile | Back`) with clean A-pose arm separation and no divider lines.
  3. Contact sheet and trial outputs saved in `work/turnaround_trial/contact_sheet.html`.
