---
type: task
title: 'Art: approve the free asset downloads to trial (animations, gear, materials)'
description: 'The user approves (or strikes) the free downloads the survey found worth a trial: KayKit and Quaternius animation sets, CMU/100STYLE mocap, KayKit and Quaternius weapons, a few CC0 materials, Quaternius Ultimate Monsters; each with its licence.'
status: draft
task_state: done
priority: 7
size: S
depends_on: [/tasks/art-free-assets-survey.md]
touches: [.okf/reference/free-art-assets.md]
tags: [art, sprites, blender, licence]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Art: approve the free asset downloads to trial

From [art-free-assets-survey](/tasks/art-free-assets-survey.md); details and licence reasoning in [Free 3D art assets](/reference/free-art-assets.md). Downloads go to `extract/art-free/<pack>/` (not committed); only rendered BAMs would ever be shipped.

## For the user
Approve each line (or strike it), then set this task `done`. The trial tasks are filed after the answer.
1. **KayKit Character Animations, free tier** (14 MB, CC0): 150+ clips covering most IE stances. Trial: retarget stand/walk/attack/cast/hit/die onto MPFB.
2. **Quaternius Universal Animation Library 1 and 2, free Standard parts** (~15 MB each, CC0): locomotion, death, melee combos. Optional: the UAL1 Pro tier is $9.99.
3. **CMU mocap BVH, a few subjects** (cgspeed conversion; "free for use in research and commercial projects", credit appreciated): realistic walk and idle for comparison.
4. **100STYLE** (CC BY 4.0, credit "The 100STYLE Dataset - Ian Mason"): optional, locomotion styles only; large (4M frames), a few BVH files are enough.
5. **KayKit Fantasy Weapons Bits, free tier** and **Quaternius Modular Weapons Pack** (CC0): replace the placeholder gear shapes, re-materialed as bone/obsidian/wood.
6. **Poly Haven / ambientCG materials** (CC0), about 6: sand, leather, bark, clay.
7. **Quaternius Ultimate Monsters** (CC0): check for insect or scorpion creatures for desert beasts.
8. Optional, needs a free Sketchfab account: **"walking reptisect"** by Stan_Vanhoof (CC BY) as a thri-kreen sculpt reference.

Not proposed: QAL-licensed Quaternius kits (ask the author first whether CC BY-SA renders are fine), anything NC, Mixamo.

## Done when
The user answered each line; approved trials are filed as tasks.

## Answer (user, 2026-12-10)
Every line was approved (1-8). Trials filed: [art-trial-free-animations](/tasks/art-trial-free-animations.md) (1-4), [art-trial-free-gear](/tasks/art-trial-free-gear.md) (5), [art-trial-free-materials](/tasks/art-trial-free-materials.md) (6), [art-trial-free-creatures](/tasks/art-trial-free-creatures.md) (7-8).
