---
type: task
title: 'Art: adopt the chosen free animation clips on the MPFB figure'
description: 'User picks clips per stance from the art-trial-free-animations sheets; then render_sprites.py --body mpfb plays them (clip_trial.py retarget) instead of the hand-keyed poses, with the credits added.'
status: draft
task_state: rejected
parent: art-trial-free-animations
priority: 6
size: M
depends_on: []
touches: [tools/blender/render_sprites.py, tools/blender/clip_trial.py, .okf/reference/free-art-assets.md]
tags: [art, sprites, blender, animation, needs-user]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-11T23:00:00Z
---

# Art: adopt the chosen free animation clips

## Questions for the user (answer before anyone claims this)
Sheets: `work/review/art-trial-free-animations/<stance>.png` and `.gif` (stand, walk, attack, cast, hit, die; today's renders in the top row of each direction). Notes per set: [free-art-assets](/reference/free-art-assets.md), "Trial on MPFB".
1. Which clip per stance (or keep today's)? The trial's suggestion: walk UAL1 Walk_Loop, stand UAL1 Idle_Loop, die UAL1 Death01, hit UAL2 Hit_Knockback, cast UAL1 Spell_Simple_Shoot, attack keep today's.
2. May stand (and die) have more frames than today's 12 and 10, so the clips play at their own pace (UAL1 Idle_Loop is 37 frames at 15 fps; squeezed into 12 it plays 3x fast)?
3. Mixing CMU or 100STYLE needs credit lines (100STYLE CC BY 4.0 is required); fine to add a credits entry?

## Blocked (worker, 2026-12-12)
Claimed by an unattended worker after the bulk promotion (cec26bb1), but questions 1-3 above have no answers yet: the clip choice per stance is a look judgement on the review sheets (all six stances' `.png`/`.gif` plus `clips.json` are in `work/review/art-trial-free-animations/`), and the credits entry is a licence decision. Nothing was changed. To unblock: write the answers under each question (e.g. "1. as suggested"), set `task_state: open`.

## Do (after the answers)
- Move the retarget from `tools/blender/clip_trial.py` into render_sprites.py as an optional per-stance clip source (`--clips`), keeping the hand-keyed sequences for the stances not adopted, and the derived ones (getup = die reversed or UAL2 LayToIdle, conjure, shoot, jab, the two-handed holds).
- The clip files stay out of git (players never run Blender); record each adopted clip's file and window so the renders can be repeated.
- Re-check gear grip (two-handed holds) and the walk speed (`WALK_PX_PER_TICK`) with the new walk's stride; rerender and check in game.

## Rejected (user, 2026-12-12)
"They are all very bad. We will not be using those." No free clip is adopted for any stance; the figures keep today's hand-keyed poses, and no clip credits are needed.
