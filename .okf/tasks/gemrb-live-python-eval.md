---
type: task
title: 'gemrb-live: find out whether the logic runner can answer GUIScript/Python questions'
description: 'Three of 40 worker runs skipped gemrb-live because it has no Python: combat details, class names, the GemRB_* API of the psionics rules. Find out whether a py/GUIScript eval tool is feasible, and at what cost.'
status: draft
task_state: proposed
parent: gemrb-live-usage-review
priority: 5
size: M
touches: [tools/gemrb_mcp.py, .okf/testing/gemrb-library-mode.md]
tags: [mcp, harness, investigation]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T09:00:00Z
---

# gemrb-live: find out whether the logic runner can answer GUIScript/Python questions

## Why
[gemrb-live-usage-review](/tasks/gemrb-live-usage-review.md) found 3 gemrb-live calls in 66 runs. Every run that needed
game state but did not use the server stopped at the same limit: the runner stubs the GUI script engine. Examples:
`ds2-weapon-to-hit-rule` wrote and deleted a probe scenario to print `GetCombatDetails`, `ds1-dual-class-name-order`
skipped the server because it cannot show class names, and `psionics-share-strength-drop` made 24 reads of
`GUIScript.cpp`. The pilot's extensions (equip into a slot, snapshot/restore, compile a test BAF) had no demand.

## Do
- Find out whether `logic_runner` can load the real GUIScript plugin with the DS Python rules, but no windows, instead
  of the stub `ScriptEngine` (see "A GUI script engine object" in `.okf/testing/gemrb-library-mode.md`). Measure what
  breaks: the window calls and `LoadScreen.*`.
- If it works, add a `py` tool (evaluate an expression and return its repr), and check it on the three examples above.
- If not, record why in the library-mode concept and close this task.

## Done when
A `py` tool answers `GemRB.GetCombatDetails(1, 0)` on a loaded DS2 game, or the concept records why it can't.
