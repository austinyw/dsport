---
type: task
title: 'Sprite pilot: one humanoid rendered from a 3D model in Blender'
description: 'Model, rig and animate one humanoid in Blender, render its sequences from the IE camera angle, write the BAMs with a script and see it stand, walk, attack, cast, get hit and die in the game: measures the real cost per creature before Phase 6 commits to 3D-rendered sprites.'
status: draft
task_state: done
priority: 4
size: L
depends_on: []
touches: [tools/blender/, tools/actors.py, tools/check_anims.py]
tags: [art, sprites, blender, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T23:59:00Z
---

# Sprite pilot: one humanoid rendered from a 3D model in Blender

Part of [Phase 6: new art](/tasks/phase-6-art.md); answers the tooling question in [Art tools](/ideas/art-tools.md).

## Why 3D (user discussion, 2026-12-02)
The DS1 sprites look poor in GemRB. Drawing every pose by hand does not scale: a BG2-style creature needs about 9 rendered orientations (GemRB mirrors the rest) x 12-18 sequences (stand, ready, walk, 3 attacks, cast, hit, die, twitch, sleep, get up, ...) x 8-15 frames, i.e. 1000-2000 consistent frames per creature, plus weapon/shield/helmet overlays for PCs. A rigged 3D model makes orientations free (a camera loop), lets one humanoid rig and its animations be retargeted to human, elf, dwarf, mul, half-giant (scaled) and most NPCs, and turns changes into re-renders. GemRB's own wiki uses this route: [Production workflow for sprite creation](https://github.com/gemrb/gemrb/wiki/Production-workflow-for-sprite-creation) ("A 3D model is created and animated with Blender"; MakeHuman body, Clint Bellanger's isometric render script, BAMs built by hand in DLTCEP). Hand drawing stays the tool for few-frame art (portraits, icons, UI).

**Result (2026-12-03): done.** The user saw the frame sheet and the in-game shots: "they look wonderful". The follow-ups are tasks under [Phase 6: new art](/tasks/phase-6-art.md): [clown colours](/tasks/sprite3d-clown-colours.md), [equipment overlays](/tasks/sprite3d-equipment-overlays.md), [build integration](/tasks/sprite3d-build-integration.md), [animation quality](/tasks/sprite3d-animation-quality.md), [non-human rigs](/tasks/sprite3d-nonhuman-rigs.md), [camera angle](/tasks/sprite3d-camera-angle.md).

## User answers (2026-12-02)
- Blender is installed: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (reports `Blender 5.3.0`, build 2026-11-10). Note: newer than the wiki's era; add-ons such as IE-AutoSpriter or MPFB may need a 5.x-compatible version.
- No Blender MCP add-on: work headless (`blender.exe --background ... --python ...`).
- Base body: MakeHuman (in Blender: the MPFB extension, or the MakeHuman app's export) is fine for now. No Mixamo/Adobe account, so the animations are keyframed by script on the MakeHuman rig, or retargeted from free motion-capture data (e.g. the CMU library; check its licence first). Downloading MPFB or mocap data still needs the user's OK per download.

## Needs the user (to start; answered above)
- Install **Blender 4.2 or later** (blender.org/download; not installed on this PC as of 2026-12-02) and say where it is (`blender.exe` path).
- Optional, for interactive work: the **Blender MCP add-on** (blender.org/lab/mcp-server: drag the install link into Blender, allow the "lab" repository, drag again; Edit > Preferences > Add-ons > BlenderMCP > start MCP server). Claude Desktop is not needed: the [Academy tutorial](https://academy.claude.com/tutorials/using-the-blender-connector-in-claude) says it "works with other MCP clients, including Claude Code" (setup: code.claude.com/docs/en/mcp; the blender.org page refuses automated fetches, so the exact `claude mcp add` line is still to be read there by the user). The batch render does not need MCP at all: `blender.exe --background file.blend --python tools/blender/<script>.py` runs headless and reproducibly from the repo.
- Pick the base body source: MakeHuman / MPFB (free, CC0 output) is the wiki's choice; Mixamo animations need an Adobe account (decide whether that is acceptable).
Then set `task_state: done`.

## Progress (2026-12-03, session paused to merge the build-queue fixes)
- Animation type chosen: **TYPE 9 `IE_ANI_TWO_FILES_3`** (one BAM per stance, 8 rendered directions, no code mirroring): see [GemRB asset creation notes](/reference/gemrb-asset-creation.md).
- `tools/blender/render_sprites.py` (headless Blender 5.3, EEVEE): a scripted placeholder mannequin (primitive parts on an 11-bone armature, a sword) with stand, walk, attack, cast, hit, die keyed on one timeline; orthographic camera 45 degrees down, 62 px/m, 128x128 frames, 8 directions; 408 frames in a few minutes; feet anchor (64, 97) in `frames.json`. A standing figure is 82 px tall (the current DS human PC: 78 px).
- `tools/sprite3d.py bam|install`: one quantized 256-colour palette (0 transparent, 1 shadow), frames cropped with the feet as centre, duplicates shared, 26 BAMs `D3HM<suffix>[E]`; `install` copies them into a built game's override and adds avatars.2da row `0x7F00 ... TYPE 9`.
- Scenario `tests/scenarios/pilot/sprite3d_pilot.json` (not in `--all`): Polymorph(0x7F00) on Player1, every stance, shots. **Not run yet**: main's `work/` was being rewritten by the rebuilder. To run it from a worktree: build Stage B with `DS_WORK=<main>\work`, render, `sprite3d.py bam build/sprite3d/frames build/sprite3d/bam`, `sprite3d.py install build/sprite3d/bam build/ds1/override`, then `harness.py tests/scenarios/pilot/sprite3d_pilot.json --stale-ok` with the same `DS_WORK`.
- **In game (2026-12-03): the pipeline works end to end.** `sprite3d_pilot` passes in D1RG1A (the arena's bout dialog holds Player1, so Polymorph never redrew it there): the mannequin stands in its selection circle at DS scale, lit from the upper left, walks, attacks, casts, takes a hit, dies and sleeps in TYPE 9 with no missing-BAM line. Note: GemRB does not log BAM loads, so only the shots prove the files were used.
- Lesson: at the 45 degree camera a body falling backward or forward lies along the view axis and reads as standing with raised arms; the death now falls sideways (onto the right side), which reads as lying in every direction.
- Low contrast: tan cloth on tan sand under the area tint; to solve with the real body's materials and the clown-colour ranges.
- Cost so far: scripting the mannequin, its 6 sequences and the pipeline took one session; a full render of 408 frames (6 sequences x 8 directions) takes about 4 minutes headless (EEVEE), conversion and install seconds.
- **MakeHuman body (2026-12-03, user OK for the download):** MPFB installed from extensions.blender.org (`blender --online-mode --command extension install --sync --enable mpfb`; build 20261010, supports Blender 5.x since 2.0.12; MakeHuman itself not needed). Headless API: `HumanService.create_human(macro_detail_dict=...)` (male 1.0, muscle 0.8), `HumanService.add_builtin_rig(body, 'default')` (163 bones, skinned by an armature modifier, faces -Y like the mannequin). `--body mpfb` retargets the mannequin's key poses (`Retarget`: rotations moved between the rigs' rest axes; MPFB's A-pose arms lowered by a fixed correction) and paints tunic, belt and boots onto body regions. `sprite3d_pilot` passes; the figure reads well in game at the current PC's height.
- Lesson 2: a fall in the figure's own axes still lies along the view axis for some IE directions; the fall is now keyed on an empty above `facing`, in world axes (toward screen left from every direction), arms along the body so the lying figure fits a 256 px frame.
- **Cost:** full render 408 frames (6 sequences x 8 directions, 256 px, EEVEE) in **46 s** headless; conversion and install seconds. A new humanoid of the same build costs only the body settings and clothing; new animation sequences are keyed once on the mannequin rig and play on every body. The real costs are elsewhere: hand-keyed animation quality (these are blocky key poses), clothing and gear assets, and non-human rigs.
- Not done in the pilot (follow-ups): clown-colour palette ranges (render each material as a 12-shade luminance gradient into the IE ranges, so PCs keep colour choice), equipment overlays (weapon/shield/helmet BAMs per stance: IE_ANI_FOUR_FILES or TWO_PIECE style), folding the render and BAMs into `build_game.py` (Blender becomes an optional build dependency, or the BAMs are committed as generated assets), better animation (more keys, mocap), non-human rigs (thri-kreen), and a review of the camera angle against DS1's own perspective.

## Goal
One humanoid (a male human PC or a common DS1 NPC such as a templar guard) shows new rendered sprites in the game: stand, ready, walk, at least one melee attack, cast, hit and die, in every orientation, with no `check_anims` warnings, and a written cost per creature (hours of modelling/rigging/animation, render time, files and size).

## Steps
1. Read before building: the wiki page above, its linked [IE-AutoSpriter](https://github.com/Incrementis/IE-AutoSpriter-) (Blender add-on that automates render-to-BAM for IWD avatars) and [ArtemiusI/IE-Animations](https://github.com/ArtemiusI/IE-Animations/tree/main); reuse what fits instead of DLTCEP's manual steps.
2. Choose the avatars.2da animation type: not `IE_ANI_TWO_FILES` (attack shares the stand cycle, see [creature-attack-sequence](/tasks/creature-attack-sequence.md)); a type with separate attack, cast and death cycles (read `CharAnimations.h`/`.cpp` in the shipped GemRB for its suffixes, cycle layout, orientation count and which orientations are mirrored).
3. Camera: orthographic, the IE angle (wiki TODO: X 45, Y 0, Z 45; compare with a DS1 screenshot and our area tiles so the figure matches the DS perspective and scale: PC height in pixels vs the current upscaled sprites).
4. Model, rig, animate in Blender (one humanoid rig reusable for the other races).
5. Render script `tools/blender/render_sprites.py` (headless): per sequence and orientation, frames with transparency; then a Python step writes the BAMs (palette or BAM v2 decision; recolourable clothing via the IE gradient palette ranges for PCs, or note it as a follow-up) and the avatars.2da row, alongside `tools/actors.py`.
6. In the game: a scenario puts the figure in an area and runs SetSequence for each stance; shots for the user; `check_anims` clean.
7. Write the cost per creature and the open questions (equipment overlays, thri-kreen rig, palette recolouring) into [Phase 6: new art](/tasks/phase-6-art.md) as follow-up tasks.

## Done when
The figure plays every listed sequence in all orientations in the game, the user has seen the shots, and the cost per creature is written down.
