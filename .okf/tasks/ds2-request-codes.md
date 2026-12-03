---
type: task
title: 'DS2 REQUEST codes: map the ones DS1 does not have'
description: 'The DS2 GPL calls REQUEST 29, 30, 33, 34, 37, 38, 44, 49 and 52 (2,300+ TODO lines); find what each does in DS2 DSUN.EXE and translate it, and check that the DS1 codes (14 ARENA_BOUT, 17, 38 ...) mean the same in DS2.'
status: draft
task_state: in-progress
priority: 4
size: M
depends_on: [/tasks/ds2-build-translator.md]
touches: [tools/translate/actions.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2 REQUEST codes

**Opened (agent, 2026-12-03):** from [ds2-build-translator](/tasks/ds2-build-translator.md). `translate/actions.py` maps REQUEST by DS1's codes (`_REQ`, `map_action`), and the DS2 build reports unknown ones: 30 (516 lines, e.g. G0330001 GPL 33@0x00d3 `REQUEST(30, gname[7], 0, 0)`), 29 (514, GPL 33@0x00c0), 49 (504, G0510001 GPL 51@0x1a7c `REQUEST(49, gname[7], 33, lnum[0])`), 37 (357, D2RG01 MAS1@0x0000), 33 (357, D2RG01 GPL48@0x00b7 `REQUEST(33, gname[7], 26016, 103082)`), 38 (226, GPL48@0x00c3), 44 (129, G1460001 GPL 146@0x00d8), 34 (124, D2RG32 MAS50@0x05ac), 52 (G29702F1 GPL 297@0x0001).

## Do
- Find DS2 DSUN.EXE's REQUEST dispatch (DS1's codes: `_REQ` in `translate/actions.py`) and name each code.
- Check that the DS1 codes the translator maps (5, 7, 9, 14, 15, 16, 17, 18, 38/CINEMATIC, ...) mean the same in DS2; a DS1-only one (ARENA_BOUT's fighters `BOUT_CELGOR`/`BOUT_FOES` are DS1 object ids) must not fire on DS2 ids.
- Translate what GemRB can do; a scenario per code.

## Done when
The DS2 build has no `REQUEST <n>:` TODO for a code with a known meaning.
