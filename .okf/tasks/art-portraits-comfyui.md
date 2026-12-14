---
type: task
title: 'Art: local ComfyUI SDXL impressionistic oil portrait batch pipeline'
description: 'Add a portrait job to art/style.json (SDXL + IP-Adapter style transfer + ControlNet structure lock + optional oil LoRA) and a batch runner tools/art_portraits.py for mass-converting extract/dso/img/gpldata/port (and ds1) into art/portraits/ with a side-by-side HTML contact sheet.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [art/style.json, tools/art_style.py, tools/art_portraits.py]
verify_none: 'dev art ComfyUI batch tool and style.json outside game builds (not imported by build_game.py/build_ds2.py)'
tags: [art, portraits, comfyui]
generated:
  by: antigravity/gemini-4-neon
  at: 2026-12-14T17:40:00Z
---

# Art: local ComfyUI SDXL impressionistic oil portrait batch pipeline

**Opened (user, 2026-12-14):** mass-convert `extract/dso/img/gpldata/port` (183 portraits, plus DS1's 112) locally through the installed ComfyUI (`sd_xl_base_1.0.safetensors`, `ip-adapter_sdxl_vit-h.safetensors`, `controlnet-union-sdxl-1.0.safetensors`) into impressionistic 90s dark-fantasy oil paintings without the glossy "AI-pretty" look.

## Done when
- `art/style.json` has a `portrait` job tuned for impressionistic oil portraits (`weight_type: "style transfer"`, low CFG `5.0`, `dpmpp_2m_sde` + `karras`, Canny structure lock, optional LoRA).
- `tools/art_style.py` supports `ipadapter_weight_type`, `canny_low`/`canny_high`, per-job `lora`/`lora_strength`, and per-job `style_refs`.
- `tools/art_portraits.py` preprocesses pixel-art portraits (square Lanczos 1024px + mild Gaussian blur to kill pixel-grid/dither), runs `--check`, `--trial`, or `--all` via ComfyUI's HTTP API, and emits an HTML side-by-side contact sheet.

## Result
Added the `portrait` job to `art/style.json`, extended `tools/art_style.py` for `style transfer` IP-Adapter mode, per-job LoRA/strength/style_refs, and Canny thresholds, and added `tools/art_portraits.py` (`--check`, `--trial`, `--all`, CLI tuning flags, and `contact_sheet.html`).
