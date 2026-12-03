---
type: task
title: 'action.ids has no SetAreaScript'
description: 'GemRB implements SetAreaScript, but the built override/action.ids does not list it, so a script or harness step using it fails to parse silently.'
status: draft
task_state: done
priority: 6
size: S
depends_on: []
touches: [tools/gen_ids.py, gemrb/override/action.ids, tools/harness.py, tests/scenarios/set_area_script.json]
tags: [scripts, ids]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-03T13:00:00Z
---

# action.ids has no SetAreaScript

## Goal
Decide whether the built `action.ids` should list `SetAreaScript` (and check for other GemRB actions the translators or scenarios may want), and add them if so.

Result: `tools/gen_ids.py` EXTRA_ACTIONS gains `406 SetAreaScript(S:Script*,I:Level*)` (BGEE 352; 406 because our extras start at 400 above BG2 and GemRB's gemact.ids, and there is no scrlev.ids in the build), regenerated into `gemrb/override/action.ids`. Scenario `set_area_script` proves it parses and installs an area script. The harness report now prints `WARN "do" action not in action.ids/gemact.ids` for a `do` step GemRB would drop silently (`harness.unknown_do_actions`, checks the outer action and ActionOverride's inner one); no existing scenario trips it.

## Context
- Found in [pc-stances-flaky](/tasks/pc-stances-flaky.md): `{"do": "SetAreaScript(\"\",7)", "who": 0}` did nothing, with no log line; `build/ds1/override/action.ids` has `ChangeAIScript` but not `SetAreaScript`. The scenario now uses `ChangeAIScript` run by the area.
- An action missing from action.ids makes `GameScript::GenerateAction` return nothing, and `ExecuteString` drops it without a message. A harness `do` step can't tell.
- Find where action.ids is generated (Stage A/B tools) before changing it.

## Done when
Either `SetAreaScript` parses in the built game (a scenario step proves it), or the task records why the list stays as it is. A harness warning for a `do` step that fails to parse would also help.

## Depends on
- None
