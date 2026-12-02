---
type: task
title: 'Missing animation CHMB1G1 (0xc800) floods the log in manual play'
description: 'A manual session (arena, then D1RG1A) logged "Couldn''t create animationfactory: CHMB1g1 (0xc800)" 26,940 times (3 MB of GemRB.log): some creature uses animation id 0xC800, which the port has no BAM for.'
status: draft
task_state: done
priority: 4
size: S
depends_on: []
touches: [tools/pregens.py, tools/harness.py, gemrb/GUIScripts/darksun/DSHarness.py, tests/scenarios/pc_stances.json]
tags: [animation, creatures, log]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T16:00:00Z
---

# Missing animation CHMB1G1 (0xc800) floods the log in manual play

## Goal
No creature in the port uses an animation id without sprites; the log stays free of `Couldn't create animationfactory` lines.

## Context
- Seen in the user's manual session on main's build (2026-12-01, `build/ds1/GemRB.log`, found while working [ultrawide-store-missing](/tasks/ultrawide-store-missing.md)): `[CharAnimations/ERROR]: Couldn't create animationfactory: CHMB1g1 (0xc800)`, 26,940 lines, so it repeats every frame while the creature is on screen. The session was a new game in the arena (D1RG2A), then a console jump of Player1 to D1RG1A [2300.1680] and a talk with Jark (DS106).
- Not looked into yet. `touches` is a guess: find which CRE has animation id 0xC800 (0xC800 is in GemRB's stock avatars range, prefix CHMB = BG "human male" paper-doll style; likely a default id written for a creature without a DS sprite, or the PC made by the new-game start), and whether the harness's run.log shows the same line in the scenarios that start in those areas.

## Findings (2026-12-01)
- The creature is the party itself: every PC CRE (DSPG11-54, DSBASE, plus the demo's protagon and riddler) inherits animation 0xC800 from the demo's `protagon.cre` template. avatars.2da maps it to CHMB1, `IE_ANI_CODE_MIRROR` (type 0), and the demo ships only `CHMB1G11` (stand/walk, 9 cycles) and `CHMB1G17` (awake, cycles 63-71).
- `CHMB1g1` is the READY stance (`CharAnimations::AddVHRSuffix`, non-2H weapon: `g1`, cycle 9 + orientation). A PC readies in dialog and near hostiles, so the error repeats every frame. Damage (g14), die (g15), sleep (g16), head turn (g12/g18), get-up (g19), cast (ca) and the attacks (a1-a9, sa/sx/ss) were missing as well.
- The harness never showed it: `tools/harness.py` filtered `Couldn't create animationfactory` as NOISE, even though most `run.log`s on main hold the line.

## Fix
- `tools/pregens.py` `pc_anim_placeholders`: for each missing CHMB1 VHR suffix the build writes a copy of G11 with 99 cycles, cycle c = G11 cycle c % 9 (every VHR stance offset is a multiple of 9, so the orientation is right). Every stance looks like standing, which includes dying and sleeping: a dead PC stays upright until the PCs get real sprites ([pc-animation](/tasks/pc-animation.md)).
- `tools/harness.py`: `animationfactory` is no longer NOISE, so a missing animation shows in every scenario report.
- New scenario step `{"no_log": "<regex>"}` (DSHarness.py emits a `log_expect` with `absent`; [Scenario format](/testing/scenario-format.md)).
- New scenario `pc_stances`: Player1 plays ready, damage, head turn, cast and attack in the arena, then sleep and ready in D1RG1A [2300.1680] (`SetSequence(n)` = `IE_ANI_*` stance), and `no_log` checks the whole run.log. With `CHMB1G1.BAM` removed from the build it fails: 421 `CHMB1g1` errors, then GemRB crashed (exit 0xC0000005) right after `SetSequence(7)`. So a missing creature animation is not only log noise, it can crash the game.
- Follow-ups filed: [pc-animation](/tasks/pc-animation.md) (real DS sprites for the party), [gemrb-crash-missing-animation](/tasks/gemrb-crash-missing-animation.md) (the crash above).
- Verified: the full build and `harness.py --all` pass, and 85/85 pass (with pc_stances); none of the runs' run.log holds `animationfactory`.

## Done when
The cause is known and fixed (the creature gets a real DS animation, or a quiet placeholder), a scenario or a log check shows no `animationfactory` error in the arena and in D1RG1A, and all scenarios pass.
