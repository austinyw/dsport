---
type: task
title: 'Rendered sprites: two-handed hold for polearm, staff and two-handed attacks'
description: 'The 2H attack suffixes (A2 A4 A6) reuse the one-handed swings, so a halberd or staff is held in the right fist alone; key a two-handed grip and render it for the 2H sequences.'
status: draft
task_state: done
verify_none: 'proven by sprite3d_two_handed (a pilot scenario outside --all, it needs the rendered BAMs from render_sprites.py --body mpfb --gear sword,halberd,staff): run with --video hidden in the worktree, PASS 9/9, 10 real attacks (Attack() on a spawned Dark Spider; combat-log expects), GemRB rates the polearm and staff two-handed melee (GetCombatDetails Style 111, IE_INV_ITEM_TWOHANDED, the flag that sets weapon type 2H) and the sword one-handed (113); shots show the halberd and staff swung with both hands on the haft, the long sword one-handed (work/review/sprite3d-two-handed-hold/attack_zoom.png, attack_sheet.png)'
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
**Result (2026-12-11): done** (first pass 2026-12-10; scenario reworked for verifier fail 1). `render_sprites.py` has two new sequences, `attack2h` (overhead chop, 10 frames) and `jab2h` (thrust, 9), and `sprite3d.py` `STANCES` maps the 2H suffixes A2 A4 to `attack2h` and A6 to `jab2h` (A1 A3 A5 A7 A8 A9 unchanged; `FALLBACK` now chains, `jab2h -> jab -> attack`, for `--seq` subsets).
- The left hand is solved per frame (`grip_left`, damped least squares on upper_arm.L XYZ + forearm.L X, elbow bends forward only) onto `GRIP2`, 0.16 m behind the right fist along the haft: one point for every weapon, since the body BAM is shared. Two-handed sequences are keyed on every frame (`every_frame`, smoothstep between the key poses) so the hand holds between keys too.
- On MPFB the mannequin-space solve missed by 105-150 mm (longer arms plus a hand), so the solve runs on the rendered rig: `Retarget.solve` / `Retarget.fk` give MPFB's posed points without the depsgraph, `grip_points` measures GRIP2 on MPFB's right grip bone (a temporary staff) and its left `metacarpal2.L` tail.
- Measured after Blender's own evaluation (`tools/blender/grip_check.py`, halberd): left hand to haft per frame, MPFB attack2h max 18 mm (one frame), jab2h 0; mannequin 4 / 5 mm; thri-kreen 0 / 0. FK matches Blender (the solver's misses equal the measured ones).
- Poses: the reused one-handed swings put the haft 0.25-0.40 m out of the left arm's reach; the dedicated poses keep both fists in front of the chest (torso turned right). The right arm's Z moves it inward only while it hangs; once raised, its Y (yaw, negative = inward) does.
- In game (`tests/scenarios/pilot/sprite3d_two_handed.json`, reworked after verifier fail 1, PASS 9/9 in the worktree with BAMs from `--body mpfb --gear sword,halberd,staff`): the weapons are start items (CreateItem into Torvak's backpack), moved into the first weapon slot by the inventory screen's own `GemRB.DragItem` / `DropDraggedItem` and selected as the action bar does (`SetEquippedQuickSlot`); Player1 then really attacks a Dark Spider (`Attack("DS54")`, 999 HP), so GemRB's combat picks the sequence and suffix. Game-produced expects: `GetCombatDetails(1, 0)` Style 111 (IE_PROFICIENCY2HANDED: the engine's two-handed melee test on `IE_INV_ITEM_TWOHANDED`, the same slot flag `Inventory` uses to set weapon type 2H) for DI01011 and DI01019, 113 for DI01012, Slot 35 (not the fist), and combat-log `min_count` 1/2/3 per weapon (10 `Performattack` lines in the run). Shots (8 per weapon, one about every 1.5 s, so each catches the 0.67 s swing only by chance): `hb_attack1` (overhead chop) and `hb_attack7` (low) show both hands on the haft, `qs_attack6` both arms raised on the staff, `s1_attack3` and `s1_attack6` the long sword in the right hand alone (`work\review\sprite3d-two-handed-hold\attack_zoom.png`, `attack_sheet.png`, `attack_shots\`; the older `SetSequence` shots and the halberd frame sheet `sheet_2h_halberd.png` are still there).
- The spider stands west of Player1: south of it, its sprite is drawn over Player1. The run's 33 `[GUIScript/ERROR]: Runtime Error:` lines are `DSHarness.SpeakerID`'s documented misses while it scans actor IDs for the spider.
- The scenario sends Player2-4 away first: standing in the party, Player1 was hidden behind the other PCs.
- Not done: the shipped BAMs need a full re-render (`--body mpfb`, default `--gear all`, about 40 min) to give every gear overlay the 2H sequences; this worktree's `build/sprite3d/bam` has only S1 HB QS.

## Verifier

### Verifier fail 1 (2026-12-10)

Reasons: The pilot scenario tests/scenarios/pilot/sprite3d_two_handed.json has to reach the two-handed attack the way the game does: equip the polearm, staff and sword through the normal inventory or start items, and have Player1 really attack a creature so GemRB's combat picks the A2/A4/A6 or A1/A5 sequence from the weapon type. Right now it calls `SetSequence(0)`/`SetSequence(13)` directly and creates the items with a `py` helper. It also needs at least one expect that checks something the game produced, not a read-back of the scenario's own CreateItem (for example, that the 2H attack suffix was loaded, or a no_log/log check tied to the attack). Then rerun it with `--video hidden` and refresh the shots in work/review/sprite3d-two-handed-hold.

- check-done-when: pass - My own run of `harness.py tests/scenarios/pilot/sprite3d_two_handed.json --video hidden` finished with exit 0, all expects ok and only the one unrelated `D2RG01.are` warning; zoomed crops of its shots (build/verify/sheet.png, zoom.png) show the halberd held in both hands (slash_s, jab_w) and the staff in both hands (jab_s), while the long sword stays in the right hand alone in all four shots.
- check-scenarios: fail - sprite3d_two_handed.json starts every attack with a raw `do SetSequence(0)` / `SetSequence(13)` and gives Player1 each weapon with a `py` CreateItem helper, so no attack ever happens the way combat would trigger one; its only expects (`HasItemEquiped` DI01011/DI01019/DI01012) just read back the items the scenario created itself, and the two-handed hold is never asserted.
- check-loosened: pass - `git diff main...HEAD -- tests/` adds one new file (tests/scenarios/pilot/sprite3d_two_handed.json) and changes no existing scenario.
- check-todo-delta: n/a - The branch changes the Blender render and sprite3d BAM tools (`render_sprites.py`, `sprite3d.py`, `grip_check.py`), not a ds1_/ds2_ translator or script patch.
- check-followups: pass - The three new tasks (harness-shot-mid-animation, sprite3d-rerender-gear-2h, sprite3d-two-handed-ready) are new scope: shooting the strike frame mid-swing, re-rendering every other gear overlay, and a two-handed ready/walk stance; none of them is needed for this task's halberd/staff attack done-when.

**Fixed (2026-12-11):** the scenario now equips through start items and the inventory's drag and drop, has Player1 really attack (`Attack()`), and checks what the game produced (`GetCombatDetails` two-handed style per weapon, combat-log attack counts); rerun with `--video hidden`, PASS 9/9, shots refreshed (see Result).
