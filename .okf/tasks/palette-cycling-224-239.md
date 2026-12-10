---
type: task
title: 'Palette cycling of 224-239 (and 1-15)'
description: 'The DS1 capture shows 224-231 and 232-239 cycling too; only the fire ramp 240-248 cycles in the port.'
status: draft
task_state: done
verify: [region_palette_cycle, fire_palette_cycle]
parent: sprite-palette-cycling
priority: 8
size: M
touches: [tools/sprites.py, tools/plain/areasrc.py]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-06T07:00:00Z
---

# Palette cycling of 224-239 (and 1-15)

## Goal
The other DS1 cycling ranges move like the fire ramp does since [sprite-palette-cycling](/tasks/sprite-palette-cycling.md).

## Context
- DSUN.EXE registers only four cycles at boot: 1-5, 6-10, 11-15 and 240-248, all delay 2, rotating toward higher indexes (opends `docs/reference/dsun-exe-re.md` 4.5.6). The port cycles 240-248 only (`sprites.fire_cycle`, ARE animations from `plain/areasrc.fire_animations`).
- But the region 07 capture pair (`ref/captures/ds1-gog-2026-12-04/dsun_026.png`, `dsun_027.png`, paletted pngs: the live DAC) also shows 224-231 (greens) and 232-239 (greys) rotated: screen index i shows PAL 7's colour of i + 2 in 026 and i + 3 in 027 (opposite direction to the fire ramp, which shows i - 3 then i - 1). So some other code (GPL, or a region load path) arms those two ranges; find it, its delay and which regions use it.
- Several ranges with different lengths need a common frame count (LCM: 8 and 9 = 72 frames), or one animation per range per tile.
- 1-15: check whether any background or sprite pixel uses them in a visible way before converting.

## Done when
A harness shot pair in region 07 shows the 224-239 colours moving.

## Result (2026-12-10)
Result: every DS1 cycle range now turns on the background; region 07's 224-231 cauldron changes colour between two shots 200 ms apart (scenario `region_palette_cycle`).
- **Source of 224-239 found**: besides the four boot `StartCycle` calls, DSUN.EXE has two more far calls `9a 87 03 e0 00` at file 0x623c2/0x6240a (StopCycle `9a bf 03 e0 00` at 0x623ce/0x62416) that arm slots 4 and 5 as `StartCycle(4|5, [0x348:0x25d|0x260], [..+1], [..+2] / 10)`. Those bytes match RESOURCE.GFF `RDAT <region id>` +0..5 (a 49-byte region record; RDAT +0x2E/+0x2F is music, music.py): two `(first, count, delay*10)` records. Region 07: (224, 8, 21) and (232, 8, 23) -> delay 2 each. 40 of 45 regions arm them (224-231/232-239 or 224-230/231-239, delay 1-4); 13, 14, 42, 44, 45 none. RDAT 26 (region 1A) has delay byte 5 in both records (-> 0: the pump's `dec counter; jnz` wraps, about once an hour, treated as still).
- **Direction**: the task's "opposite direction" was a misread: i+2 = i-6 mod 8, so 026 -> 027 is 7 pump steps for both the fire ramp (s 3 -> 1 mod 9) and the greens (s 6 -> 5 mod 8). All ranges rotate the same way. Also: boot slot 2 (11-15) has delay 1, not 2 (bytes `66 68 05 00 01 00`).
- **1-15**: boot ranges, background use is small (D1RG0D 105 tiles, a few in 03/0B/22/29/2B/2C); included, since they cycle in DS1 too.
- **Port**: `sprites.BOOT_CYCLES`, `region_cycles`, `cycle_steps` (one turn = round(count*delay*15/18.2) frames at 15 fps; fire stays at 15), `cycle_image`; area yaml key `cycles: [[first, count, delay], ...]` replaces `fire_cycle: true`; `plain/areasrc.cycle_animations` makes one ARE animation per 64 px tile and range, the BAM stores each ramp step once and a cycle that repeats them at the range's speed. BAM names are now `D` + 7 base-36 chars of the SHA-1 (6 hex digits would collide with ~10k BAMs).
- **Cost**: D1RG06 has 8391 animations (3015 fire, 1953 224-231, 3423 232-239), 1B similar. Build `build/ds1` 863 -> 1047 MB (override BAMs named D + 7 chars: 10,492 / 217 MB, main 1818 / 39.7 MB of which 1413 DF fire BAMs / 32 MB). Fire scenario load time 11 s vs 10 s on main (dummy video), 21 s vs 19 s (hidden).
- **Not done**: static actor sprites still cycle only the fire ramp (`sprites.static_bam`): [actor-sprite-region-cycles](/tasks/actor-sprite-region-cycles.md), proposed.
