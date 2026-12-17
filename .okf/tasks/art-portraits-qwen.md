---
type: task
title: 'Art: add local Qwen-Image-Edit-2509 FP8 backend and cache-busted contact sheet to art_portraits.py'
description: 'Add jobs.portrait_qwen (Qwen-Image-Edit-2509 FP8 + Qwen2.5-VL-7B + Lightning 8-step LoRA) to art/style.json, qwen_edit_graph() to tools/art_style.py, and --engine qwen + --pre-upscale xbrz + ?v=<mtime> contact_sheet.html cache-busting to tools/art_portraits.py.'
status: draft
task_state: done
priority: 6
size: S
depends_on: [/tasks/art-portraits-kontext.md]
touches: [art/style.json, tools/art_style.py, tools/art_portraits.py]
verify_none: 'dev art ComfyUI batch tool and style.json outside game builds'
tags: [art, portraits, comfyui]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T22:42:00Z
---

# Art: add local Qwen-Image-Edit-2509 FP8 backend to art_portraits.py

## Result
Added `jobs.portrait_qwen` (`art/style.json`), `qwen_edit_graph()` (`tools/art_style.py`), and `--engine qwen`, `--pre-upscale xbrz`, and `?v=<mtime>` cache-busting for `contact_sheet.html` (`tools/art_portraits.py`).
