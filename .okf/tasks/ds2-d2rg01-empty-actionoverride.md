---
type: task
title: 'DS2: empty ActionOverride errors on loading D2RG01'
description: 'Loading D2RG01 logs 12 "ActionOverride failed ... String0: , String1: / 1" errors for DS131-DS138, DS136_2 and DS432-DS434; find which translated script emits an ActionOverride with no action and fix it.'
status: draft
task_state: open
priority: 5
size: S
touches: [tools/translate/actions.py, tools/translate/bafbuild.py]
tags: [ds2, translator]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T00:00:00Z
---

# DS2: empty ActionOverride errors on loading D2RG01

**Opened (agent, 2026-12-03):** seen in scenario `ds2_exit_d2rg01` (partial build `build_ds2.py ab 32 1 3b`), log summary: one `[GameScript/ERROR]: ActionOverride failed for object and action: String0: , String1: / 1. Object: <name>` each for DS131, DS132, DS134, DS135, DS136, DS136_2, DS137, DS138, DS432, DS433, DS434. The action inside the override looks empty or unparsed. DS1 shows the same line in `exit_side_effects` / `dialog_call_loop` (noted in [trigger-box-condition](/tasks/trigger-box-condition.md)); check whether it is one shared translator cause.

## Done when
D2RG01 loads without these errors (or the task records which are harmless and why), and all scenarios pass.
