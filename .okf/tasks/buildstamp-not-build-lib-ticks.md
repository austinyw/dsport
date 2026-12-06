---
type: task
title: 'Exclude tools/lib_ticks/ from buildstamp NOT_BUILD inputs'
description: 'buildstamp._is_input treated non-.py files under tools/lib_ticks/ (CMakeLists.txt, logic_runner.cpp) as DS1+DS2 game build inputs, causing unnecessary full game rebuilds and DS2 suite gate requirements.'
status: draft
task_state: done
priority: 5
size: S
parent: gemrb-library-logic-runner-build
depends_on: []
touches: [tools/buildstamp.py]
verify_none: "tools/buildstamp.py is excluded from build inputs (NOT_BUILD); verified with receipt.py --selftest and buildstamp._is_input check"
tags: [process, build]
generated:
  by: antigravity/gemini
  at: 2026-12-06T12:42:00Z
---

# Exclude tools/lib_ticks/ from buildstamp NOT_BUILD inputs

**Opened (agent, 2026-12-06):** discovered while resuming [gemrb-library-logic-runner-build](/tasks/gemrb-library-logic-runner-build.md). `tools/buildstamp.py`'s `NOT_BUILD` list excluded `tools/tracy/` but not `tools/lib_ticks/`, so `tools/lib_ticks/CMakeLists.txt` and `logic_runner.cpp` were classified as DS1 and DS2 game build inputs even though neither `build_game.py` nor `build_ds2.py` reads them.

## Result
Added `'tools/lib_ticks/'` to `NOT_BUILD` in `tools/buildstamp.py`. Verified with `tools/receipt.py --selftest` and `buildstamp._is_input('tools/lib_ticks/logic_runner.cpp', set()) == False`.
