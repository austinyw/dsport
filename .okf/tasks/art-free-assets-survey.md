---
type: task
title: 'Art: survey free 3D models, rigs and animations we may use (itch.io and others)'
description: 'Exploratory: find free meshes, rigs, animations and textures (itch.io, OpenGameArt, Quaternius, Kenney, Poly Pizza, Sketchfab, CMU mocap and others) that fit Dark Sun figures and gear, and record exactly what each licence lets us do, to judge whether they can replace building our own models.'
status: draft
task_state: done
verify_none: 'survey only: a reference page and a needs-user task, no game, tool or test change'
priority: 7
size: M
depends_on: []
touches: [.okf/ideas/art-tools.md, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-08T14:00:00Z
---

# Art: survey free 3D models, rigs and animations we may use

**Opened (user, 2026-12-08):** "there's also a chance we can skip this entirely and just use free models, rigging, animation, meshes from itch.io". Exploratory: what exists, and what can be freely used.

**Result (2026-12-10): done.** [Free 3D art assets](/reference/free-art-assets.md): CC0 animation sets (KayKit Character Animations, Quaternius UAL 1/2) plus CMU and 100STYLE mocap cover most IE stances once retargeted onto MPFB; CC0 weapon packs give most gear shapes; Poly Haven / ambientCG give materials; human bodies stay MPFB and the thri-kreen stays our own (nothing fits). NC sources are excluded and QAL kits need the author's word (BAMs ship under CC BY-SA 4.0). itch.io browse, OpenGameArt and Blender Studio refused the fetcher (403). Downloads to approve: [art-free-assets-downloads](/tasks/art-free-assets-downloads.md).

## Why
The image-to-model tasks ([sprite3d-kiln-trial](/tasks/sprite3d-kiln-trial.md), [sprite3d-image-to-mesh](/tasks/sprite3d-image-to-mesh.md), [art-concept-sheets](/tasks/art-concept-sheets.md)) build every figure ourselves. Ready-made assets could skip most of that, and good animations would fix the weakest part today: hand-keyed key poses ([sprite3d-animation-quality](/tasks/sprite3d-animation-quality.md)).

## Do (survey only: no downloads; each download needs the user's OK)
1. Sources: itch.io (3D asset packs, filtered by free and by licence), OpenGameArt, Quaternius and Kenney (CC0), Poly Pizza, Sketchfab (CC licences only), Blender Studio, Poly Haven and ambientCG (materials), CMU and other free motion-capture libraries, plus anything they point to. Mixamo needs an Adobe account, which the user declined (2026-12-02): list it only as excluded.
2. What to look for: humanoid bodies and rigs (and whether animations retarget to the MPFB / mannequin bone names in `tools/blender/render_sprites.py`); non-humans (thri-kreen-like insects, desert beasts); animation sets covering the IE stances (stand, ready, walk, 3 attacks, cast, hit, die, sleep, get up); gear (bone, obsidian, wood, chitin weapons and armour, since Athas is metal-poor); desert or ruin props for later.
3. Licence per asset, read from its own page and licence file, not from the store's tag:
   - The terms: CC0, CC-BY (attribution file), CC-BY-SA, non-commercial, "free for games but no redistribution of the asset", custom.
   - What we would ship: rendered BAMs only, not the models (route chosen in [sprite3d-build-route](/tasks/sprite3d-build-route.md)). Record whether that is allowed, whether modifying the model is allowed, and whether a free fan port counts as allowed use.
   - Note anything that excludes us: non-commercial clauses if the port's own licence conflicts, "no AI training" if we would train a style LoRA, region limits.
4. Fit: does the style survive our camera at sprite size (render one candidate only if the user OKs its download)?

## Done when
- `.okf/reference/free-art-assets.md` lists the candidates by role (body, rig, animation, creature, gear, material): link, author, licence, what we may do with it, fit notes, and a verdict.
- [Art tools](/ideas/art-tools.md) links it, with a short answer: can free assets replace our own models for humans, the thri-kreen, gear and animation, or only some of them?
- A short `needs-user` task lists the downloads worth trying, each with its licence, for the user to approve.
