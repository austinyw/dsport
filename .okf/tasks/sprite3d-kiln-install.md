---
type: task
title: 'Rendered sprites: user installs blender-kiln and a Blender MCP server'
description: 'The user installs the blender-kiln Claude Code plugin (github.com/elithril/blender-kiln, MIT), a Blender MCP server and gltf-transform, so sprite3d-kiln-trial can test it as the image-to-model route.'
status: draft
task_state: done
priority: 7
size: S
depends_on: []
touches: [.okf/ideas/art-tools.md]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Rendered sprites: user installs blender-kiln and a Blender MCP server

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## What kiln is (read 2026-12-08 from its README, v3.0)
- A Claude Code plugin/skill on top of a Blender MCP server: "describe an object or show a photo, and Claude builds a clean 3D model in Blender". Default route: Claude scripts the geometry, then cleans, textures (CC0 Poly Haven), checks and exports (GLB/FBX). A photo gives a measured scripted rebuild. Optional AI meshes: TRELLIS.2 (local or Hugging Face Space), TripoSR, Hunyuan3D 2.x on request; FLUX.1-schnell for concept art; optional rigging (SkinTokens, Rigify) and motion (Kimodo, UniMate).
- Default route needs no GPU and no paid service. Runs headless in a background Blender; `/kiln batch` runs unattended.
- Blender 4.4+ (tested 5.0 / 5.2; ours is 5.3.0, untested there). Benchmarked on macOS only; Windows needs `git config core.symlinks true` or the plugin install route.
- Licences: kiln MIT; watch the optional parts: RMBG-2.0 (used by TRELLIS.2) and UniMate are CC BY-NC 4.0, DINOv3 is Meta-gated, Hunyuan3D excludes the EU, UK and South Korea.
- Local TRELLIS.2 needs about 20-22 GB of memory at peak and 31 GB of weights: above this PC's 16 GB VRAM. The free Hugging Face quota is about 3.5 GPU-minutes a day.

## For the user
Install, then report what is installed and where, and set this task `done`:
- A Blender MCP server: the official Blender Lab MCP (blender.org/lab/mcp-server) or `mcp-for-blender` (`uvx mcp-for-blender install-addon`, port 9876), enabled in Blender 5.3.
- The plugin: `/plugin marketplace add elithril/blender-kiln`, `/plugin install blender-kiln@blender-kiln`, then `/kiln setup`.
- `npm install -g @gltf-transform/cli` (recommended by kiln).
- Optional parts (SkinTokens, UniMate, local TRELLIS.2) are not needed for the trial.

## Done when
The user reports kiln and the MCP server installed (then [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md) runs), or drops the idea.

## Installed (user, 2026-12-10)
- blender-kiln 3.0.0 plugin (marketplace `elithril/blender-kiln`), at `C:\Users\austi\.claude\plugins\cache\blender-kiln\blender-kiln\3.0.0`.
- Blender MCP: ahujasid's `mcp-for-blender` add-on 2.3 (protocol 19, up to date) in `%APPDATA%\Blender Foundation\Blender\5.3\scripts\addons\blender_mcp.py`, serving on port 9876 in Blender 5.3.0 (`C:\Program Files\Blender Foundation\Blender 5.3`, not on PATH). Its asset libraries and generators are all off. Telemetry is off.
- `gltf-transform` and `gltfpack` (npm global). No AI backend (scripted default); `gradio_client` not installed (only for the optional HF Spaces).
- The plugin's kiln-studio MCP server failed to connect in the install session; restart Claude Code before the trial uses Studio.
