---
type: task
title: 'Rendered sprites: trial blender-kiln as the image-to-model route'
description: 'Use blender-kiln to build the thri-kreen and one gear item from images, feed the results through render_sprites.py, and compare them with the current scripted figures at game size.'
status: draft
task_state: open
priority: 7
size: M
depends_on: [/tasks/sprite3d-kiln-install.md]
touches: [tools/blender/render_sprites.py]
tags: [art, sprites, blender, needs-quiet]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Rendered sprites: trial blender-kiln as the image-to-model route

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

**Tools switched off (user, 2026-12-11):** the `blender-kiln` plugin and the user-scope `blender` MCP server were turned off so ordinary sessions and unattended workers stop paying for them on every request. Before starting, ask the user to turn them back on and restart Claude: `claude plugin enable blender-kiln@blender-kiln` and `claude mcp add blender -s user -- uvx mcp-for-blender`.

## Context
- Today every figure is built by script in `tools/blender/render_sprites.py` (MPFB human body; the thri-kreen and gear from primitives, cones and metaballs). Kiln could replace the hand-scripted shapes with better meshes. Details and licence notes: [sprite3d-kiln-install](/tasks/sprite3d-kiln-install.md).
- Image inputs: the thri-kreen miniature photos in [sprite3d-thrikreen-model-rework](/tasks/sprite3d-thrikreen-model-rework.md) are for anatomy, proportions and colour only. Do not rebuild them by measurement or texture from them. Use our own concept sheets from [art-concept-sheets](/tasks/art-concept-sheets.md) when they exist, else DS1's own art or a text description.

## Do
1. Check it runs on this PC: Windows, Blender 5.3, headless.
2. Build the thri-kreen (kiln's default scripted route, then its AI route only through a model whose licence allows our use) and one gear item (a shield or helmet).
3. Import each into the render pipeline: keep the rig contract (the mannequin's leg and upper-arm bone names, so shared sequences still key it), the clown-colour material roles and the signed-off camera. Do not use kiln's own rigging unless it keeps those bone names.
4. Render the stance set and write side-by-side shots (current scripted figure, kiln figure, DS sprite) at game zoom to `work/review/sprite3d-kiln-trial/`.
5. Note the cost per figure (minutes of agent time, render time) and every model and licence used.

## Done when
The shots and cost notes exist, and a short `needs-user` task asks the user whether kiln becomes the route for new figures and gear.

## Blocked (worker, 2026-12-11)
- An unattended worker claimed this task, but the tools it needs are still off: `claude plugin list` shows `blender-kiln@blender-kiln` 3.0.0 `Status: ✘ disabled`, and `claude mcp list` has no `blender` server. No work was started.
- **User:** to run this trial, turn both back on (`claude plugin enable blender-kiln@blender-kiln`, `claude mcp add blender -s user -- uvx mcp-for-blender`), restart Claude, then set `task_state: open` and run it in an interactive session (the plugin costs every request, so you may prefer not to leave it on for unattended workers). Or leave it parked while the tools stay off.

## Tools back on (user, 2026-12-18)
`claude plugin list`: blender-kiln 3.0.0 enabled; `claude mcp list`: `plugin:blender-kiln:kiln-studio` and `blender` (`uvx mcp-for-blender`) both Connected. kiln-studio runs `python3`, which was the Microsoft Store stub; `python3.exe` is now a copy of Python 3.13 in `%LOCALAPPDATA%\Programs\Python\Python313`. Open again, tagged `needs-quiet` (interactive session with Blender open, as the Blocked note says).
