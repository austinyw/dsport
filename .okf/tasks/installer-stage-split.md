---
type: task
title: 'Stage A/B split and install.py'
description: 'Plaintext-pipeline step 3: build_game.py becomes Stage B; install.py wraps extract + compile + deploy.'
status: draft
task_state: open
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

## Depends on
- [Areas, actors and exits as plaintext sources](/tasks/plaintext-areas.md)
- [Area art as png sources](/tasks/plaintext-area-art.md)
- [Area and creature strings through strings.tra](/tasks/area-strings-tra.md)
