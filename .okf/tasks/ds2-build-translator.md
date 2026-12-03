---
type: task
title: 'DS2 build: the translator over the DS2 GPL'
description: 'Run translate.driver and bafbuild over the DS2 GPLDATA in build_ds2.py: dialogs (.d), area and object scripts (.baf), strings.tra, exits, journal and stores into work/ds2/src.'
status: draft
task_state: open
priority: 3
size: L
depends_on: [/tasks/ds2-build-actors-items.md]
touches: [tools/build_ds2.py, tools/build_game.py, tools/translate/driver.py, tools/translate/bafbuild.py, tools/exits.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 build: the translator over the DS2 GPL

**Opened (agent, 2026-12-03):** split from [ds2-build-stage-a](/tasks/ds2-build-stage-a.md). `tools/build_ds2.py` writes the DS2 area sources into `work/ds2/src`. The translator needs the actor placements, so this waits on [ds2-build-actors-items](/tasks/ds2-build-actors-items.md).

## Do
- Follow build_game.extract from "exits" to "hidden cell doors": `driver` over `g.gpldata`, `bafbuild.translate_inits`, talk dialogs, USEWITH, name-wide actions, cell doors. Factor the shared steps out of build_game.extract rather than copying them. DS1 output must stay identical.
- The DS2 GPL disassembly is done ([ds2-gpl-disassembly](/tasks/ds2-gpl-disassembly.md)), and earlier tasks already ran the translator on DS2 scripts ([ds2-script-translation-stall](/tasks/ds2-script-translation-stall.md), [ds2-loop-dialogs-too-deep](/tasks/ds2-loop-dialogs-too-deep.md)). Read their notes first.
- File a task for each translator gap, with its GPL offset.
- Sounds: the DS2 build writes DS2's BVOC as `D2S<nnn>.WAV` (`music.sound_effects`, ds2-ui-art-rules), but `translate/actions.py` plays `D1S<nnn>`: pass the prefix with the `audio` context (DS2's sound ids from `sound_effects`' return).

## Done when
`build_ds2.py` writes DS2 dialogs and scripts that Stage B compiles without errors (baf.compile_dir raises on any bad .baf).
