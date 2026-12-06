---
type: task
title: 'Palette-cycling sprite colours'
description: 'DS cycles palette entries 240-252 (fire, water); our BAMs hold them still.'
status: draft
task_state: done
priority: 7
size: M
depends_on: [sprite-palettes.md]
touches: [tools/sprites.py, tools/actors.py]
verify: [fire_palette_cycle]
tags: [art]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T05:00:00Z
---

# Palette-cycling sprite colours

**Result (2026-12-06):** done for the fire ramp 240-248 in DS1: every background tile with ramp pixels gets an ARE animation (15 frames, one ramp turn a second) and static actors get the same frames; scenario `fire_palette_cycle` (D1RG06's lava fall). 224-239 left to [palette-cycling-224-239](/tasks/palette-cycling-224-239.md).

## Goal
Sprites whose pixels use the cycling entries (240-252: the fire ramp 240-248 in PAL 1, greens/greys 249-252) animate like DS's palette cycling.

## Context
- [Sprite palettes](/tasks/sprite-palettes.md) gave placed sprites their region's palette; the cycling entries keep the region's base colours.
- GemRB BAMs have one fixed palette and no palette cycling, so the native way is frames: for a static sprite (one frame, e.g. braziers, torches), write a cycle of N frames, each with the pixels at 240-248 shifted by one step through the ramp (same palette, remapped indices). About 1761 OBJEX bitmaps touch 240-252.
- First find DS's cycle: which entries rotate, in which direction and at what rate (DSUN.EXE palette code, or a capture).

## Evidence (2026-12-04)
The DS1 capture of region 07 (`ref/captures/ds1-gog-2026-12-04/dsun_026.png` vs `dsun_027.png`, and against GPLDATA PAL 7) differs from the stored palette only in indexes 224-248, the same colours shifted: these are the cycling ranges. Compare 026 and 027 (taken one second apart) index by index to read the cycle lengths and direction ([DS1 screen captures](/reference/ds1-captures.md)).

## Done when
A harness shot pair (two moments) shows a fire sprite's colours moving.

## Depends on
- [sprite-palettes](/tasks/sprite-palettes.md)

## Result (2026-12-06)
- **The cycle**: DSUN.EXE arms four cycles at boot, 1-5, 6-10, 11-15 and 240-248, delay 2 (opends `docs/reference/dsun-exe-re.md` 4.5.6, `tools/region-render/src/lib.rs` `PaletteCycle`), each step moving colours toward higher indexes. The capture pair agrees for the fire ramp: screen index i shows PAL 7's colour of i - 3 in `dsun_026` and i - 1 (= i - 10) in `dsun_027`, 7 (+9n) steps apart, so about 9 steps a second fits (18.2 Hz timer / 2). The capture also shows 224-231 and 232-239 rotating the other way (i + 2, then i + 3), which the boot table lacks: follow-up [palette-cycling-224-239](/tasks/palette-cycling-224-239.md). DS2 arms no cycle (opends asset-bindings 4), so DS2 builds are unchanged.
- **Frames**: `sprites.fire_cycle` remaps ramp pixels to `240 + (p - 240 - step) mod 9` over 15 frames (step = k*9//15): one turn a second at GemRB's 15 fps.
- **Where**: most fire scenery (braziers, the lava falls) is not an actor but baked into the tilemap (`ActorBuilder.candidates` keeps only scripted or SCMD-2 objects). So Stage B (`plain/areasrc.fire_animations`, enabled by the yaml's `fire_cycle: true`, which `rgn2area.convert` sets for D1 areas) adds one ARE animation per 64 px tile holding ramp pixels (door tiles left out), BAM = only those pixels cropped, named `DF` + 6 hex digits of its SHA-1 (identical tiles share one). Static actors (`sprites.static_bam`, DS1) get the frames too. Creature BAMs stay still.
- **Numbers**: 6826 animations in DS1, 1413 distinct BAMs, 34 MB in the override; D1RG06 (3015 tiles) and D1RG1B (3299) are lava areas, the others have 0-73.
- **Proof**: `fire_palette_cycle` asserts the brazier tile's BAM `DF6DB929` has 15 frames; its two shots 200 ms apart differ in 9358 px (the lava fall and lava edge). `--prove`: main FAIL, branch PASS.

## Verifier

### Verifier fail 1 (2026-12-06)

Reasons: the verifier passed it, but session.py finish refused: sprite-palette-cycling: ds1: flaky (passed only on rerun): pickup_pile sprite-palette-cycling: ds2: flaky (passed only on rerun): ds2_allegiance, ds2_death_give, ds2_faction_staged sprite-palette-cycling: merge refused (nothing merged), the suite gate (finish-suite-gate): task sprite-palette-cycling has no `verify: [scenario, ...]` (the scenarios that prove it) and no `verify_none: <reason>` line: add one to its task file and commit

- check-done-when: pass - `harness.py fire_palette_cycle` returned PASS, and the difference between its `fire_cycle_a.png` and `fire_cycle_b.png` covers 9,457 px (bounding box 575,57-1199,623), all on the lava fall and the lava edge, so the fire's colours move between the two shots.
- check-scenarios: pass - `fire_palette_cycle` loads D1RG06 and checks the animation file that the build itself produced (`DF6DB929`, which must have 15 frames), then takes two shots of the game drawing the area; no step sets the value it checks, and `--prove` gave "main's game FAIL, this build PASS".
- check-loosened: pass - `git diff main...HEAD -- tests/` only adds the new file `tests/scenarios/fire_palette_cycle.json`; no existing scenario was touched.
- check-todo-delta: n/a - this is sprite and area art conversion (`tools/sprites.py`, `tools/plain/areasrc.py`, `tools/actors.py`), not script translation.
- check-followups: pass - the one task this branch files, `palette-cycling-224-239.md`, covers the 224-239 (and 1-15) colour ranges, which are outside this task's fire-ramp "Done when".
