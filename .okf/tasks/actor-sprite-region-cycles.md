---
type: task
title: 'Region palette cycles in static actor sprites'
description: 'Static DS1 actor sprites cycle only the fire ramp 240-248; the region RDAT ranges (224-239) and the boot 1-15 bands stand still on them.'
status: draft
task_state: done
parent: palette-cycling-224-239
priority: 8
size: M
touches: [tools/sprites.py, tools/actors.py]
verify: [actor_region_palette_cycle, fire_palette_cycle]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T12:00:00Z
---

# Region palette cycles in static actor sprites

## Goal
A static DS1 sprite placed in a region (drawn with GPLDATA PAL <region>) cycles the same ranges the background does there.

## Context
- [palette-cycling-224-239](/tasks/palette-cycling-224-239.md) made the background cycle every DS1 range: `sprites.BOOT_CYCLES` plus `sprites.region_cycles(resource, rid)` (RDAT bytes 0-5), one ARE animation per tile and range (`plain/areasrc.cycle_animations`), each range at its own speed (`sprites.cycle_steps`).
- `actors.py` builds static actors with `sprites.static_bam(..., cycle=not ds2)`, which only remaps 240-248 (`sprites.fire_cycle`). OBJEX sprites use 224-239 (the region tint) a lot, and the region 07 capture (`ref/captures/ds1-gog-2026-12-04/dsun_026.png`/`027`) shows 16 cycling indexes on screen while that region's background has only 4 tiles with 224-239 pixels: most of what moves there is probably sprites.
- One BAM has to hold every range of the sprite, but the ranges have different frame counts (8 colours delay 2: 13 frames, 9 colours delay 2: 15), so either a common timeline (LCM is too long: 195 frames; rounding every delay-2 range to one turn a second is 12 % off for 8 colours) or a separate overlay. The BAM must be per region (palette and ranges differ), check how actors.py shares BAMs between regions first.

## Done when
A harness shot pair in region 07 shows a placed sprite's 224-239 pixels moving.

**Result (2026-12-11):** done, in region 39 (D1RG27) instead of 07. Static DS1 actors now cycle every range their region's background cycles: `actors.add_to_area` passes `area.cycles` (boot 1-15, 240-248 and the RDAT ranges) to `sprites.static_bam`, whose `palette_cycle` builds one common loop for the ranges the sprite uses (`common_timeline`: the shortest loop of at most 60 frames with every range within 3 % of its speed, else the least-error one; a lone range keeps `cycle_steps`' length, so fire-only sprites are unchanged at 15 frames). Script-created actors (no region) get the boot ranges. The one-BAM-per-object rule stays: an object placed in regions with other ranges keeps the first region's, counted in `pal_clash` (6 in this build). Scenario `actor_region_palette_cycle`: the Bridge of Memory (OJFF 1364, 40 px in 224-230) has a 17-frame loop (main: 1, `--prove` FAIL on main by the frame assert, PASS here), and its two shots 1.81 s apart differ on all 16 bridge pixels in 224-230 not under the party; `fire_palette_cycle` still passes.

## Open question (needs-user, 2026-12-11)
The work is committed and `--prove` passed, but the suite gate could not finish because the machine ran out of commit memory while other workers were building. Gate runs: (1) DS1 `monster_stats_ds1` failed, fixed on main (merged in); (2) DS1 16/16, DS2 build `MemoryError` (Stage A not seeded: main's build lock was held for over 40 min); (3) DS1 `fire_palette_cycle` failed on the serial-Stage-B bug fixed here; (4) on a14f5284: DS1 16/16 PASS, then the DS2 build died at `build pool: 1 workers` (15.2 GB free) with no traceback; (5) the retry stopped DS1 after one scenario and the DS2 build died again. **Please run `session.py gate actor-sprite-region-cycles --build` in this worktree when fewer workers are running** (pitfalls.md: the cure is fewer workers). If it prints "finish precheck passed", set `task_state: done` and finish.

## Findings
- **Region 07 has no placed static sprite with 224-239 pixels.** A survey of every DS1 region's ETAB (actor candidates: SCMD 2 or trigger ids, creatures left out) found only two placed static sprites using their region's RDAT ranges in all of DS1: OJFF 1364 in region 39 (40 px) and OJFF 62 in region 40 (2 px). Region 07's four candidates are creatures. Baked scenery (all other ETAB objects) was already cycled by the background's tile animations. So the region 07 capture's extra cycling indexes are not static actors: see the follow-up.
- Combined ranges cannot always be exact: 8 colours delay 2 (13.19 frames) with 9 colours delay 2 (14.84) is best at 14 frames (6 % off each way) within 60 frames; region 39's own pair lands at 17 frames.
- **Serial Stage B dropped every palette-cycle animation** (found by the gate, fixed here): `areasrc.compile_dir`'s no-pool path (taken since build-pool-commit-cap whenever `pool_workers` falls to 1 under low free commit) built areas with `load()` and never called `cycle_animations`, so `fire_palette_cycle` failed (`DI13EPOE` missing; override 5797 files against main's 15149). Both paths now run `_compile_area_job`.
- GemRB does play the static actor's loop (it is the actor: `DestroySelf` on DS1364 removes the bridge from the shot); a shot pair about one loop apart looks frozen (pitfalls.md, the shot-spacing line).

**Resolved (2026-12-17):** after merging main (the fire-frame anchor and `build_toggled` in `actors.py` now pass the region's cycles too), `harness.py --prove actor_region_palette_cycle` OK (main FAIL, this build PASS) and the DS1 and DS2 gates passed with the finish precheck, so the open question above is settled.
