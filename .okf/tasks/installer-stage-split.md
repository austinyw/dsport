---
type: task
title: 'Stage A/B split and install.py'
description: 'Plaintext-pipeline step 3: build_game.py becomes Stage B; install.py wraps extract + compile + deploy.'
status: draft
task_state: done
priority: 2
size: M
depends_on: [/tasks/plaintext-areas.md, /tasks/plaintext-area-art.md, /tasks/area-strings-tra.md]
touches: [tools/build_game.py, tools/install.py (new)]
tags: [pipeline, installer]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Stage A/B split and install.py

## Goal
`install.py --game ds1 --source <GOG dir> --gemrb <GemRB dir>` produces a playable install; hand edits in `patches/<game>/` override src by name.

## Done when
A clean run of install.py from an empty work dir passes all scenarios.

## Result
2026-11-27: `build_game.py` split into `extract()` (Stage A, also writes `bin/` for the remaining binaries and `game.yaml`) and `compile_game()` (Stage B over src + `patches/ds1/` → `work/ds1/merged/`); `tools/install.py` verifies GemRB and the source hashes, dumps records, runs A and B. Clean run from an empty work dir: output equal to the old build up to strrefs (TLK order: binary strings first); 33/33 scenarios pass (prisoner_free once flaky: dialog opened in state s8, passed on rerun). See [Plaintext sources pipeline](/pipeline/plaintext-sources-pipeline.md).

## Depends on
- [Areas, actors and exits as plaintext sources](/tasks/plaintext-areas.md)
- [Area art as png sources](/tasks/plaintext-area-art.md)
- [Area and creature strings through strings.tra](/tasks/area-strings-tra.md)
