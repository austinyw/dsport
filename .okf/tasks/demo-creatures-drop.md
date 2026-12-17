---
type: task
title: 'Stop shipping the demo creatures RIDDLER and RABBIT'
description: 'The build copies the GemRB demo''s riddler.cre/riddler.dlg/rabbit.cre and the RABB BAMs into the override although nothing in Dark Sun places them; they are the only creatures check_anims warns about.'
status: draft
task_state: done
verify: [ds1_default_party]
priority: 8
size: S
depends_on: []
touches: [tools/build_game.py]
tags: [animation, build, cleanup]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T12:00:00Z
---

# Stop shipping the demo creatures RIDDLER and RABBIT

## Goal
The build's `anims:` check prints no warning: the demo's leftover creatures are not shipped.

## Context
- [build-check-stance-bams](/tasks/build-check-stance-bams.md): `tools/check_anims.py` warns that 0xc800 CHMB1 (used by `RIDDLER`) and 0xd000 RABB (used by `RABBIT`) lack 13 stance BAMs each. No area, script or dialog of the port references either CRE (only the demo's own `riddler.dlg`).
- `actors.py` and `translate/bafbuild.py` read `rabbit.cre` as a template from `paths.DEMO`, not from the override, so dropping the override copies does not affect them.
- CHMB1 itself must stay in avatars.2da (the demo protagonist template; see [missing-animation-chmb1](/tasks/missing-animation-chmb1.md)).

## Approach
Add `rabbit`, `riddler` and the `rabb` BAM prefix to `DEMO_SKIP` in `tools/build_game.py`; rebuild and check that the `anims:` lines are gone.

## Done when
The build prints `anims: every creature animation has all its stance BAMs` and `harness.py --all` passes.

## Result
Result: `DEMO_SKIP` in `tools/build_game.py` also skips `rabb` (rabbit.cre, rabbG11/G17.bam) and `riddler` (.cre/.dlg). The DS1 build prints `anims: every creature animation has all its stance BAMs`; `build/ds1/override` holds no rabb*/riddler* file and keeps CHMB1G11.BAM. DS2 uses the same copy loop (`build_game.compile_game`).
