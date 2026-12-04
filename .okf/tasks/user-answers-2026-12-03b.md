---
type: task
title: 'User answers 2026-12-03 (second round)'
description: 'Records the user''s answers on the camera, the tavern texts, the resolution, FluidSynth as a prerequisite and git LFS.'
status: draft
task_state: done
priority: 3
size: S
depends_on: []
touches: [README.md, .okf/tasks/sprite3d-camera-angle.md, .okf/tasks/sprite3d-camera-signoff.md, .okf/tasks/tavern-rumours-review.md, .okf/tasks/resolution-default-user-check.md, .okf/tasks/music-gm-posix.md, .okf/tasks/sprite3d-build-integration.md]
tags: [workflow]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# User answers 2026-12-03 (second round)

**Result:** done.
- [sprite3d-camera-angle](/tasks/sprite3d-camera-angle.md): keep 50/68, stretch figures taller; done. [sprite3d-camera-signoff](/tasks/sprite3d-camera-signoff.md) applies it (its state `todo` fixed to `open`).
- [tavern-rumours-review](/tasks/tavern-rumours-review.md): "looks great"; done, which unblocks the rumour follow-ups.
- [resolution-default-user-check](/tasks/resolution-default-user-check.md): 900 and 1080 both look fine; still needs the default height and whether to start fullscreen.
- FluidSynth: listed in README.md as a recommended requirement for Linux/macOS (apt/brew), OPL2 music without it; [music-gm-posix](/tasks/music-gm-posix.md) checks the commands and adds an install.py hint.
- [sprite3d-build-integration](/tasks/sprite3d-build-integration.md): git LFS does not shrink history without a remote; recorded why and when it would.
