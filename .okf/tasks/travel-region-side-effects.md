---
type: task
title: 'Side effects of travel-region handlers'
description: 'Move handlers that exits.py made into travel regions are skipped, so their text/flags/conditions are lost.'
status: draft
task_state: done
priority: 2
size: M
depends_on: []
touches: [tools/exits.py, tools/translate/bafbuild.py, tools/build_game.py, tools/translate/core.py, tools/translate/driver.py, tests/scenarios/exit_side_effects.json]
tags: [translator, exits]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-11-24T07:51:15Z
sources:
  - id: plan-md
    resource: git:77ea09f:PLAN.md
    title: 'PLAN.md (removed; tasks moved here)'
---

# Side effects of travel-region handlers

## Goal
Keep the travel region and also run the handler's other effects (or gate the travel on its conditions).

Result (2026-11-27): done. The 50 exits stay travel regions (exit cursor, party gathering) but have no destination; their script is the translated handler, which GemRB runs when the party uses the exit, so prompts ("Do you wish to leave this area?"), gates, flags and NPC moves happen and the handler's own TELEPORT moves the party. gname[4] (region) is static in region handlers (fixes a wrong DestroySelf of DS205 on leaving region 2). Scenario `exit_side_effects` (gate closed: nothing; No: stays, no re-prompt; Yes: side effects + D1RG29). Reachability unchanged (30/32). Notes in [Translator internals](/translation/translator-internals.md).

## Done when
Those handlers appear as scripts; a scenario crosses one exit and sees the side effect.

## Depends on
- Nothing: this task can start now.
