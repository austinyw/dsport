---
type: task
title: 'Rendered sprites: two-handed hold for polearm, staff and two-handed attacks'
description: 'The 2H attack suffixes (A2 A4 A6) reuse the one-handed swings, so a halberd or staff is held in the right fist alone; key a two-handed grip and render it for the 2H sequences.'
status: draft
task_state: done
verify_none: 'proven by sprite3d_two_handed (a pilot scenario outside --all, it needs the rendered BAMs): run with --video hidden in the worktree on BAMs from render_sprites.py --body mpfb --gear sword,halberd,staff, PASS 4/4; shots show the polearm and staff held with both hands, the long sword one-handed (work/review/sprite3d-two-handed-hold); grip_check.py measured the left hand within 18 mm of the haft on MPFB'
parent: sprite3d-gear-models
priority: 8
size: M
touches: [tools/blender/render_sprites.py, tools/sprite3d.py]
tags: [art, sprites, blender, equipment]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-04T12:00:00Z
---

# Rendered sprites: two-handed hold for polearm, staff and two-handed attacks

Follow-up of [gear models](/tasks/sprite3d-gear-models.md).

## Facts
- `render_sprites.py` `GEAR` now has every ITM animation code; the long ones (`halberd` HB, `staff` QS, `spear` SP) point forward from the right fist with 0.35-0.45 m behind the hand, held one-handed in every sequence.
- GemRB picks `A2` `A4` `A6` (slash, backslash, jab) for a two-handed `WeaponType`; `sprite3d.py` writes them from the one-handed sequences ([animation quality](/tasks/sprite3d-animation-quality.md)). A body BAM and every gear overlay share the suffix, so 2H sequences need their own rendered body frames plus a pass per gear item (about 1 min EEVEE per item each).
- The left hand would have to reach the haft: a pose with `forearm.L` brought across, or an IK target on the haft.

## Done when
A halberd and a staff attack with both hands on the haft in game (shots), one-handed weapons unchanged.

## Result
**Result (2026-12-10): done.** `render_sprites.py` has two new sequences, `attack2h` (overhead chop, 10 frames) and `jab2h` (thrust, 9), and `sprite3d.py` `STANCES` maps the 2H suffixes A2 A4 to `attack2h` and A6 to `jab2h` (A1 A3 A5 A7 A8 A9 unchanged; `FALLBACK` now chains, `jab2h -> jab -> attack`, for `--seq` subsets).
- The left hand is solved per frame (`grip_left`, damped least squares on upper_arm.L XYZ + forearm.L X, elbow bends forward only) onto `GRIP2`, 0.16 m behind the right fist along the haft: one point for every weapon, since the body BAM is shared. Two-handed sequences are keyed on every frame (`every_frame`, smoothstep between the key poses) so the hand holds between keys too.
- On MPFB the mannequin-space solve missed by 105-150 mm (longer arms plus a hand), so the solve runs on the rendered rig: `Retarget.solve` / `Retarget.fk` give MPFB's posed points without the depsgraph, `grip_points` measures GRIP2 on MPFB's right grip bone (a temporary staff) and its left `metacarpal2.L` tail.
- Measured after Blender's own evaluation (`tools/blender/grip_check.py`, halberd): left hand to haft per frame, MPFB attack2h max 18 mm (one frame), jab2h 0; mannequin 4 / 5 mm; thri-kreen 0 / 0. FK matches Blender (the solver's misses equal the measured ones).
- Poses: the reused one-handed swings put the haft 0.25-0.40 m out of the left arm's reach; the dedicated poses keep both fists in front of the chest (torso turned right). The right arm's Z moves it inward only while it hangs; once raised, its Y (yaw, negative = inward) does.
- In game (`tests/scenarios/pilot/sprite3d_two_handed.json`, PASS in the worktree with BAMs from `--body mpfb --gear sword,halberd,staff`): DS1's polearm DI01011 and staff DI01019 show both hands on the haft, the long sword DI01012 still swings one-handed. Shots and the halberd frame sheet in `D:\Downloads\gemrb\dsport\work\review\sprite3d-two-handed-hold\` (`ingame_zoom.png`, `sheet_2h_halberd.png`). Shots land about 0.6 s after `SetSequence`, near the end of the 0.67 s swing, so they show the recovery frames, not the strike; the sheet shows every frame.
- The scenario sends Player2-4 away first: standing in the party, Player1 was hidden behind the other PCs.
- Not done: the shipped BAMs need a full re-render (`--body mpfb`, default `--gear all`, about 40 min) to give every gear overlay the 2H sequences; this worktree's `build/sprite3d/bam` has only S1 HB QS.
