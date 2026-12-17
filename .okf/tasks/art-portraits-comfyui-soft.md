---
type: task
title: 'Art: soften ComfyUI portrait defaults (drop Canny, smooth harmonious oil prompt, CFG 4.5, denoise 0.62)'
description: 'Update art/style.json jobs.portrait to match the user portrait style spec: drop Canny ControlNet (which carved harsh creases around nose/lips/philtrum), use soft-to-medium value transitions and fluid sweeping impasto prompt, CFG 4.5, denoise 0.62, ipadapter_weight 0.45.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/art-portraits-comfyui-tune.md]
touches: [art/style.json]
verify_none: 'dev art style.json outside game builds'
tags: [art, portraits, comfyui]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T18:06:00Z
---

# Art: soften ComfyUI portrait defaults

## Result
Updated `art/style.json` `jobs.portrait` (`controlnet_strength: 0.0`, `cfg: 4.5`, `denoise: 0.62`, `ipadapter_weight: 0.45`, soft harmonious fluid-impasto prompt + harsh-crease negative). Visually verified on DSO `00001` and `00012` (~9-10s/portrait).
