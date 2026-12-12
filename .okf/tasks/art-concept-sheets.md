---
type: task
title: 'Art: our own concept sheets for figures and gear with SDXL'
description: 'Generate front, side and back concept sheets in the shared art style for the thri-kreen, a few gear items and one DS1 NPC, so 3D modelling and image-to-3D have references we may use freely.'
status: draft
task_state: done
priority: 8
size: M
depends_on: [/tasks/art-painted-comfyui-install.md, /tasks/art-style-spec.md]
touches: [work/review, art/concept]
verify_none: art generation only; no game file, tool or scenario changes (art/concept/make_sheets.py is not a build input)
tags: [art, sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T13:00:00Z
---

# Art: our own concept sheets for figures and gear with SDXL

**Opened (user, 2026-12-08):** asked for tasks for the image-to-model pipeline and the parts it shares with the painted-area work ([art-painted-comfyui-install](/tasks/art-painted-comfyui-install.md)); the user installs every tool themselves.

## Why
The thri-kreen references are commercial miniature photos: anatomy and colour only. Concept sheets we generate ourselves can be traced, measured and fed to image-to-3D ([sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md), [sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md)).

## Do
- In ComfyUI with SDXL and the settings of [art-style-spec](/tasks/art-style-spec.md): front, side and back views on a plain background, same pose (A-pose for bodies), neutral light, for the thri-kreen, a DS1 templar guard, a bone shield, an obsidian-edged weapon.
- Keep the DS1 sprite and box-art traits (silhouette, colours) as the brief; no IE game art in the inputs.
- Save the sheets and the exact workflow JSON (prompt, seed, models) to `work/review/art-concept-sheets/`.

**From art-style-spec (2026-12-11):** `tools/art_style.py --trial concept --subject "..."` runs the spec's `concept` job (11 s). The first try, a thri-kreen with plain SDXL base, gave it wings and filled the lower half with hatted figures: expect to need a stronger subject prompt (four arms, no wings), "wings" in the negative, and maybe a pose ControlNet.

## Done when
The sheets and workflows exist, and a short `needs-user` task asks the user to pick or reject each.

## Result (2026-12-11)
**Result:** 12 sheets (4 subjects x seeds 18071995, 424242, 1066), each with its exact ComfyUI API graph, in `work/review/art-concept-sheets/` (`NAME_SEED.png` + `NAME_SEED.json`; `contact.png` = all 12 in one grid), made by `art/concept/make_sheets.py OUTDIR [subject ...]` (committed; 7 s a sheet after a 45 s first model load). The user picks in [art-concept-sheets-pick](/tasks/art-concept-sheets-pick.md).
- Settings: the spec's `concept` job, SDXL base, 1344x768, IP-Adapter weight **0** (the spec's style_refs are BG/IWD/PST crops, so no IE game art goes in), no ControlNet; a per-subject prompt (bodies: "three views side by side ... A-pose"; items: "item concept sheet ... single object") and a per-kind negative (bodies add "wings, multiple characters, crowd, scenery, dynamic pose"). Briefs are DS1 traits in words only.
- Looked at the contact sheet: "wings" in the negative removed the wings and the crowd of the art-style-spec trial; every body sheet is one figure in repeated views. Still wrong: the thri-kreen has **two arms, not four**, in all three seeds and wears cloth in two (1066 is the most insectoid: mantis head, chitin legs); the templar guard has hair or a hood in 2 of 3 despite "bald"; the "obsidian-edged" sword came out as a plain bronze/steel sword in all three (no shard edge); the bone shields read as bone and hide (18071995 closest to lashed bones). Items are laid out as variants rather than strict front/side/back.
- Four arms: prompt words alone do not do it on SDXL base; a pose ControlNet from a four-armed A-pose blockout is proposed as [art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md).
