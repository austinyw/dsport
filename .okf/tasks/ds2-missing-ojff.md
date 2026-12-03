---
type: task
title: 'DS2 objects with no OJFF: script-made creatures and placed effects'
description: 'DS2 scripts create objects 281, 412, 440, 552, 1001, 1016, 2205, 3340, 4411, 5043 and place effects 3454, 6748, 8009 that OBJEX.GFF has no OJFF for; find what they are.'
status: draft
task_state: open
priority: 5
size: S
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/actors.py, tools/sprites.py, tools/build_game.py]
tags: [ds2]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 objects with no OJFF

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). The DS2 build (`build_game.translate_game`) reports `280 script-created creatures (no OJFF: [281, 412, 440, 552, 1001, 1016, 2205, 3340, 4411, 5043])` and `6 placed effects (no OJFF: [3454, 6748, 8009])`; the effects get no BAM (the build skips them instead of failing), the creatures no CRE.

## Do
- Find the CLONE/TRANSFORM/PLACE_OBJECT calls that name them (grep the DS2 disassembly) and what DS2 DSUN.EXE draws for an id with no OJFF (another resource, a computed id, or dead code).
- Build them from where the art really is, or document why they stay out.
