---
type: task
title: 'Walk mode shows no walk animation: the character glides'
description: 'In walk mode the character slides along with no walking animation; jog shows its animation.'
status: draft
task_state: open
priority: 2
size: M
depends_on: []
touches: [tools/sprite3d.py, tools/blender/render_sprites.py, gemrb/]
tags: [sprites]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-19T04:00:00Z
---

# Walk mode shows no walk animation: the character glides

**User report (2026-12-19, play-test of DS2 on Windows; may apply to DS1 too):**
"jogging shows the job animation but walking does not. my character just glides"

## Do
- Find which animation GemRB plays when walking (not running) for the PC's animation type, and whether our sprites ship it: a missing walk cycle in the BAM set, a wrong cycle index, or a stance mapped to stand. Compare with the run cycle that works ([sprite3d-walk-speed-ingame](/tasks/sprite3d-walk-speed-ingame.md) matched stride to move rate).
- Check every PC and NPC animation type both games use, not only the one seen.

## Done when
- A harness scenario moves a PC in walk mode and checks the walk cycle is played (current cycle/frame advancing, not the stand cycle), for each animation type the party can have; both games.
