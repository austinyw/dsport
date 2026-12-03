---
type: task
title: 'Rendered sprites: build writes avatars.2da rows from a mapping table; check_anims learns TYPE 9'
description: 'Route-independent part of putting 3D-rendered animations in the build: a data table maps creatures or PC figures to rendered animations, build_game.py writes their avatars.2da rows (instead of sprite3d.py install patching a built game), and check_anims.py checks TYPE 9 animations.'
status: draft
task_state: done
priority: 5
size: M
depends_on: [/tasks/sprite-3d-pilot.md]
touches: [tools/build_game.py, tools/sprite3d.py, tools/actors.py, tools/check_anims.py]
tags: [art, sprites, build, claude-only]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T12:00:00Z
---

# Rendered sprites: build writes avatars.2da rows from a mapping table; check_anims learns TYPE 9

Split from [sprite3d-build-integration](/tasks/sprite3d-build-integration.md) (the part that does not wait for the Blender-or-committed-BAMs choice).

## Goal
- A data table (next to the other build data) lists which creatures or PC figures use which rendered animation (resref prefix, avatars.2da settings).
- `build_game.py` writes those avatars.2da rows itself (move the patch logic out of `sprite3d.py install`), only for animations whose BAMs are present, so a build without them keeps the DS sprites.
- `check_anims.py` understands TYPE 9 animations (expected BAM names per stance and orientation) and checks the rendered ones.

Result (2026-12-03): a fresh Stage B build with the pilot BAMs in `build/sprite3d/bam` has the `0x7f00 D3HM` TYPE 9 row and `check_anims` reports nothing for it; without BAMs `add_to_game` skips the entry and leaves avatars.2da as before.

## Done when
With the pilot BAMs present, a fresh build has the pilot's avatars.2da rows without `sprite3d.py install`, and `check_anims` passes on them; without the BAMs the build is unchanged.
## Notes (2026-12-03)
- Table: `gemrb/sprite3d.json` (`anims`: `anim` id, `prefix`, `space`, `palette`, `for`). The pilot entry is `0x7F00 D3HM`.
- BAM dir: `paths.SPRITE3D` = `$DS_SPRITE3D`, default `<OUT>/sprite3d/bam` (where `sprite3d.py bam` writes in the pilot workflow). [sprite3d-build-route](/tasks/sprite3d-build-route.md) points it at the chosen source (committed `art/` folder or a Blender render step).
- `sprite3d.add_to_game(ovr)` (called by `build_game.compile_game` right after avatars.2da is written, and by `sprite3d.py install [bam dir] [override]` for a built game): an entry whose 28 BAMs are all present gets copied and its TYPE 9 row added or replaced; no BAMs = skipped silently (build unchanged), a partial set = a WARNING.
- `sprite3d.py bam` now also writes the bare `<prefix>` / `<prefix>E` BAMs (HIDE has no suffix in `AddMMRSuffix`), so 28 BAMs, not 26.
- `check_anims`: TYPE 9 (`_MMR` = `AddMMRSuffix`, mirror false), and every table id present in avatars.2da is checked for all stances even when nothing uses it yet; the selftest checks `sprite3d.bam_names` against the TYPE 9 names.
