---
type: task
title: 'Build check: every creature animation has a BAM for each stance'
description: 'Stock GemRB crashes on PlaySequence/SetSequence when the stance BAM is missing; the build should fail (or warn) when any CRE in the port uses an animation id whose stance BAMs are not all shipped.'
status: draft
task_state: done
priority: 5
size: M
depends_on: []
touches: [tools/check_anims.py, tools/build_game.py, .okf/conversion/actor-conversion.md]
tags: [animation, build, crash]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-02T02:40:00Z
---

# Build check: every creature animation has a BAM for each stance

## Goal
No creature in the port can crash the shipped GemRB through a scripted stance change: the build reports every animation id used by a CRE whose stance BAMs are not all present.

Result (2026-12-02): `tools/check_anims.py` runs at the end of every Stage B build: `anims: WARNING` per animation id (CRE or scripted `Polymorph`) with missing stance BAMs, `anims: ERROR` (build fails) when a resolvable `PlaySequence`/`SetSequence`/`PlaySequenceGlobal` reaches one. Today: no errors (no script changes stances), no PC gaps; warnings only for the demo leftovers RIDDLER (CHMB1) and RABBIT (RABB), filed as [demo-creatures-drop](/tasks/demo-creatures-drop.md). `check_anims.py --selftest` covers the names for TYPE 0/3/11/13 and the error path; details in [Actor conversion](/conversion/actor-conversion.md).

## Context
- [gemrb-crash-missing-animation](/tasks/gemrb-crash-missing-animation.md): `PlaySequenceCore` in GemRB 0.9.5 dereferences a null `CharAnimations::GetAnimation()` when the stance's BAM is missing, so `SetSequence`/`PlaySequence` on such an actor crashes. The fix is upstream only (`pr-playsequence-missing-anim`); the user's stock GemRB keeps the bug.
- PCs are covered by `pc_stances` (`no_log` on `animationfactory`); other creatures are not. avatars.2da rows without any BAM in the build today: 0x0300 SPSMPUFF, 0x0400 SKLH, 0x1000 MWYV.
- The BAM names per stance follow `CharAnimations::GetAnimResRef` by animation TYPE (avatars.2da column); see [missing-animation-chmb1](/tasks/missing-animation-chmb1.md) for the VHR suffixes.

## Approach
Collect animation ids from every CRE in `build/ds1/override` (and `Polymorph`/`ChangeAnimation` arguments in compiled scripts), map them through avatars.2da, derive the BAM names for each stance the animation type uses, and report the missing ones at the end of the build. Fail the build only if a scripted `PlaySequence`/`SetSequence` targets such a creature, else warn.

## Done when
The build prints the missing stance BAMs per animation id (none for the PCs), a unit test covers the name derivation for the types the port uses, and `harness.py --all` passes.
