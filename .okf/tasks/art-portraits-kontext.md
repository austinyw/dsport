---
type: task
title: 'Art: add local FLUX.1-Kontext-dev FP8 backend to art_portraits.py'
description: 'Add jobs.portrait_kontext to art/style.json, kontext_graph() to tools/art_style.py, and --engine kontext (default) to tools/art_portraits.py so DSO/DS1 portraits can be repainted locally with full natural-language instructions via ComfyUI.'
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
  at: 2026-12-14T18:18:00Z
---

# Art: add local FLUX.1-Kontext-dev FP8 backend to art_portraits.py

## Result
Added `jobs.portrait_kontext` (`art/style.json`), `kontext_graph()` (`tools/art_style.py`), and `--engine kontext` (default) to `tools/art_portraits.py`. Installed `flux1-dev-kontext_fp8_scaled.safetensors`, `clip_l.safetensors`, `t5xxl_fp8_e4m3fn_scaled.safetensors`, and `ae.safetensors` into ComfyUI and visually tested on DSO `00008.png`.
