---
type: task
title: 'Rendered sprites in the build: Blender optional, or committed BAMs'
description: 'Make 3D-rendered creature animations part of the normal game build instead of a manual render + sprite3d.py install, deciding whether Blender becomes an optional build dependency or the generated BAMs are committed.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/build_game.py, tools/sprite3d.py, tools/actors.py, tools/paths.py]
tags: [art, sprites, blender, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T03:00:00Z
---

# Rendered sprites in the build: Blender optional, or committed BAMs

Follow-up of [sprite-3d-pilot](/tasks/sprite-3d-pilot.md); part of [Phase 6: new art](/tasks/phase-6-art.md).

## Goal
A build includes the rendered creature animations and their avatars.2da rows on its own, and a creature can be switched from its DS sprite to a rendered one by data, not by hand.

## Options (decide with the user)
- **Blender as an optional build dependency** (`paths.py` finds `blender.exe`, e.g. `$DS_BLENDER`): Stage B renders when the figure sources change (cache the frames by a hash of the render script + figure settings), else reuses them; without Blender the build keeps the DS sprites. Render time is small (46 s per figure, 408 frames).
- **Committed generated BAMs** (e.g. `gemrb/override/` or a new `art/` folder): no Blender for users; the render scripts regenerate them. Original art made by us, so no licensing problem with the converted SSI data rule; but binary churn in git.
- Either way: `build_game.py` writes the avatars.2da rows (today `sprite3d.py install` patches a built game) and a table maps which creatures or PC figures use which rendered animation; `check_anims.py` learns TYPE 9.

## User decision (2026-12-03)
**No Blender for a user install** (far too heavy). The route is **committed BAMs, later**: keep the rendered BAMs out of git while the figures are still being tweaked (each re-render would add ~1.4 MB per figure to history), and commit them once a figure is final, ready for install. Until then builds use the DS sprites, and a renderer session adds the BAMs to its own build (`$DS_SPRITE3D`, `sprite3d.py install`) as today. Follow-up: [sprite3d-build-route](/tasks/sprite3d-build-route.md), now `later` until the figures are final.

## Question for the user (2026-12-03, answered above)
Which route should rendered creature animations take into the build?
1. **Blender as an optional build dependency**: `paths.py` finds `blender.exe` (`$DS_BLENDER` or the default install path); Stage B renders when the figure sources change and caches the frames by a hash of the render script and figure settings; without Blender the build keeps the DS sprites (so a build on a machine without Blender looks different).
2. **Commit the generated BAMs** (e.g. a new `art/` folder): every build has them with no Blender; the render scripts regenerate them by hand; binary churn in git each time a figure changes (pilot figure: 408 frames).

Recommendation: option 2 (committed BAMs) while there are only a few figures, since builds stay reproducible without Blender; switch to option 1 if re-renders become frequent. Answer by writing the choice here and setting `task_state: done`; the build work is filed as [sprite3d-build-route](/tasks/sprite3d-build-route.md), and the route-independent part (mapping table, avatars.2da rows written by the build, `check_anims` TYPE 9) as [sprite3d-build-avatars](/tasks/sprite3d-build-avatars.md).

## Size of the rendered BAMs (user question, 2026-12-03)
The pilot figure (one human male, `D3HM*`, 14 stance BAMs plus 14 `...E` equipment-overlay BAMs, 408 frames each set) is 28 BAMs, 9.6 MB on disk, the largest 0.49 MB; gzip -9 packs them to 1.4 MB, about what git stores. So a committed figure costs about 1.4 MB of repository per render; a re-render adds another 1.4 MB to history. Ten figures: ~14 MB per full re-render. Measured on `build/sprite3d-anim/bam` (main checkout).

## Git LFS? (user question, 2026-12-03)
Not now. LFS shrinks a *clone*: the repository keeps small pointer files and the BAMs live on an LFS server, and a clone downloads only the versions it checks out. dsport has no remote, so there is no LFS server, and the local `.git/lfs` store keeps every version anyway: the history on this disk would not shrink, and every tool and worktree would need git-lfs installed. It becomes worth it once dsport is pushed to a host with LFS (GitHub, GitLab), and switching then is one `git lfs migrate import --include="art/**/*.BAM"`. Until then, at ~1.4 MB per figure render, plain git is fine; if re-renders get frequent, keep only the render inputs in git and the BAMs in the build (option 1).

## Done when
The chosen route is in the build: a fresh build shows a rendered figure for at least the pilot's mapping, `check_anims` covers it, and the pilot scenario no longer needs `sprite3d.py install`.
