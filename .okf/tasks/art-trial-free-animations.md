---
type: task
title: 'Art: trial the free animation sets on the MPFB figure'
description: 'Download KayKit Character Animations, Quaternius UAL 1+2 (free parts), a few CMU BVH subjects and a few 100STYLE BVHs; retarget stand/walk/attack/cast/hit/die onto MPFB and compare them with today''s clips.'
status: draft
task_state: done
parent: art-free-assets-downloads
priority: 7
size: M
depends_on: []
touches: [tools/blender/clip_trial.py, tools/blender/render_sprites.py, tools/clip_trial_sheet.py, .okf/reference/free-art-assets.md]
verify_none: 'a review trial: nothing in the build reads clip_trial.py or its frames; render_sprites.py only gained an import guard (main() runs only as the Blender script), and the gate still runs because tools/blender/ is a run tool'
tags: [art, sprites, blender, animation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T23:30:00Z
---

# Art: trial the free animation sets

Approved by the user (2026-12-10) in [art-free-assets-downloads](/tasks/art-free-assets-downloads.md), items 1-4. Licences and links: [Free 3D art assets](/reference/free-art-assets.md), "Animations".

## Do
- Download into `extract/art-free/<pack>/` (never committed): KayKit Character Animations free tier, Quaternius UAL 1 and UAL 2 free Standard parts, a few CMU (cgspeed BVH) walk/idle subjects, a few 100STYLE BVHs.
- Map their bone names to `MPFB_BONES` and retarget stand, walk, attack, cast, hit and die onto the MPFB pilot figure (the `Retarget` sampling `render_sprites.py` uses, or a Blender retarget add-on).
- Render the pilot's stances with the best clip per stance, beside today's renders.
- Record the bone maps, which set wins per stance, and credit lines (CMU appreciated, 100STYLE required) in the reference page.

## Done when
A side-by-side review sheet in `work/review/art-trial-free-animations/` and a `needs-user` follow-up asking the user which clips to adopt.

## Result
Done 2026-12-11. All four packs downloaded into `extract/art-free/` (KayKit free 1.1, UAL1 and UAL2 Standard through itch.io's free download flow; six CMU BVHs from the github mirror; five 100STYLE BVHs read out of the 1.47 GB Zenodo zip with HTTP Range requests). New `tools/blender/clip_trial.py` retargets 21 clips (KayKit 6 stances, UAL1 6, UAL2 attack and hit, CMU stand/walk/die, 100STYLE stand and three walks) onto the MPFB figure with render_sprites.py's camera and light, and `tools/clip_trial_sheet.py` builds the sheets. render_sprites.py only gained `if __name__ == '__main__'` so clip_trial.py can import its scene and figure.
- Check: each limb's direction on MPFB equals the source's to 0.0 degrees in all 21 clips (`limb_miss_deg` in `work/review/art-trial-free-animations/clips.json`), so the sheets show the source motion, not retarget error.
- Review sheet: `work/review/art-trial-free-animations/<stance>.png` (rows: today, then each set, d1 SW and d6 E) and `<stance>.gif` (side by side at 15 fps) for stand, walk, attack, cast, hit, die.
- Best per stance (my reading of walk, attack and die sheets; stand, cast and hit sheets not inspected by eye): walk UAL1 Walk_Loop (CMU 02_01 close), stand UAL1 Idle_Loop, die UAL1 Death01 (KayKit Death_A close), hit UAL2 Hit_Knockback or UAL1 Hit_Chest, attack none clearly better than today (UAL1 Sword_Attack plays from a sideways stance; UAL2 Sword_Regular_A is a short low lunge; KayKit flails), cast UAL1 Spell_Simple_Shoot or KayKit Ranged_Magic_Spellcasting. KayKit's stylised arms look wrong on MPFB's realistic proportions. Details, bone maps and credit lines in [free-art-assets](/reference/free-art-assets.md), "Trial on MPFB".
- Open glitch: KayKit's attack frame 4 jumps about 50 px sideways (hips travel).
- Follow-up (proposed): [art-adopt-free-animations](/tasks/art-adopt-free-animations.md), the user picks which clips to adopt.
