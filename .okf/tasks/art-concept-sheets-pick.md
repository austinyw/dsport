---
type: task
title: 'Art: pick or reject the SDXL concept sheets'
description: 'The user looks at the 12 concept sheets of art-concept-sheets (thri-kreen, templar guard, bone shield, obsidian sword; 3 seeds each) and keeps or rejects each, so the 3D tasks know which references they may trace.'
status: draft
task_state: done
priority: 6
size: S
parent: art-concept-sheets
depends_on: [/tasks/art-concept-sheets.md]
touches: [.okf/tasks/art-concept-sheets-pick.md]
tags: [art, sprites, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T22:00:00Z
---

# Art: pick or reject the SDXL concept sheets

## Why
[art-concept-sheets](/tasks/art-concept-sheets.md) made 12 sheets with our own prompts (no IE art in the inputs); only the user can judge which read as Dark Sun and are worth tracing or feeding to image-to-3D ([sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md)).

## Do (user)
- Open `work/review/art-concept-sheets/contact.png` (all 12 in a grid; full size as `NAME_SEED.png`, the exact ComfyUI graph as `NAME_SEED.json`).
- For each subject (`thrikreen`, `templar_guard`, `bone_shield`, `obsidian_sword`) write keep / reject per seed (18071995, 424242, 1066) and what is wrong, into this file.
- Known faults: the thri-kreen has two arms in all three (four-arm fix proposed in [art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md)); no sword has an obsidian edge; two templars have hair or a hood.

## Done when
Every sheet is marked keep or reject, and any re-run wanted is filed as a task.

## Open questions (user)
A worker claimed this on 2026-12-12 and set it to needs-user, because only you can make the keep/reject call. Below is a first pass from looking at `contact.png`. These are suggestions, not decisions: overwrite each line with your own keep / reject.

| sheet | seed | first-pass note | suggest |
|---|---|---|---|
| thrikreen | 18071995 | Antlered insect head, green and orange armour, a staff. Two arms. Reads more like a costumed humanoid than a mantis. Turnaround is broken (sketch panels in the middle). | reject |
| thrikreen | 424242 | Lean insectoid in a wrap and loincloth, bone blade, front/side/back views. Two arms. The head reads as a hat. | maybe (silhouette only) |
| thrikreen | 1066 | Most mantis-like: thin limbs, claws, beaked head, front/side/back views, gythka-like poles. Two arms. | keep (base for the four-arm re-run) |
| templar_guard | 18071995 | Bald, red scarf, staff, tunic. Only 2 clean views; the middle panels are faint sketches. | maybe |
| templar_guard | 424242 | Bald, white cap, orange sash, staff, clean front/side/back. Best turnaround. | keep |
| templar_guard | 1066 | Red hood, spear, front/side/back. The hood breaks the bald-templar look. | reject (hood) |
| bone_shield | 18071995 | Pale round shields with bone rims; 7 variants and no front/back pairing. Reads as bone. | maybe |
| bone_shield | 424242 | Small round shields, mostly leather/brown with spikes; little bone. | reject |
| bone_shield | 1066 | Big shell-like shield with bone ribs and spikes, front and back. Strongest bone read. | keep |
| obsidian_sword | 18071995 | 3 straight blades, pale (bone or bronze), no black glass. | reject |
| obsidian_sword | 424242 | A black blade, but the other two items are axes (and look like metal). | reject |
| obsidian_sword | 1066 | Dark scabbarded blades, metal look, no obsidian edge. | reject (re-run wanted) |

If you want re-runs, the obvious ones are: the four-arm thri-kreen (already proposed as [art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md)) and an obsidian sword prompt with a wooden or bone core and knapped black glass edges. A worker files these as tasks once you confirm.

## Decision (user, 2026-12-12)
- **Keep:** all nine non-thri-kreen sheets: templar_guard, bone_shield and obsidian_sword, seeds 18071995, 424242 and 1066 ("everything looks good except the thri-kreens"). The first pass's maybe/reject notes on these are overruled; no obsidian sword re-run is wanted.
- **Reject:** all three thri-kreen sheets. None is accurate: every one has two arms. The four-armed sheet is [art-concept-thrikreen-four-arms](/tasks/art-concept-thrikreen-four-arms.md) (and its run task); until it gives one, no thri-kreen concept is approved for tracing or image-to-3D ([sprite3d-image-to-mesh-trellis-run](/tasks/sprite3d-image-to-mesh-trellis-run.md) waits for it).
