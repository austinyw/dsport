---
type: task
title: 'gemrb-live: find out whether the logic runner can answer GUIScript/Python questions'
description: 'Three of 40 worker runs skipped gemrb-live because it has no Python: combat details, class names, the GemRB_* API of the psionics rules. Find out whether a py/GUIScript eval tool is feasible, and at what cost.'
status: draft
task_state: done
parent: gemrb-live-usage-review
priority: 5
size: M
touches: [tools/gemrb_mcp.py, tools/lib_ticks.py, tools/lib_ticks/logic_runner.cpp, .okf/testing/gemrb-library-mode.md, CLAUDE.md]
verify: [creature_items, ds2_death_clone_loot]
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

## Result
Done (2026-12-12). It works: the runner's new `PY`/`PYHEX` command starts the real GUIScript plugin on first use, as
a side engine (the core keeps the stub, so a session with `py` ticks the same as the batch scenarios), and the
`gemrb-live` MCP server has a `py` tool (REPL-style: a trailing expression returns its repr). Checked on the three
examples: `GemRB.GetCombatDetails(1, 0)` on a loaded DS2 game returns ToHitStats Total 18 / AC Total 4 / APR 2;
`DSRecord.Classes(1)` on DS1 returns `[('Gladiator', 3)]` and `DSRecord.Lines(1)` the record text;
`DSPsionics.MaxPSP(1)` 16, `GetPSP(1)` (16, 16). What broke: creating a window (`LoadWindow`, `CreateView` of type
255) crashed the runner with 0xc0000005, so those and the game-flow calls (`EnterGame`, `QuitGame`, `LoadGame`,
`SaveGame`, `SetNextScript`) now raise `RuntimeError`. `gemrb_mcp.py --selftest` covers `py` (ok, 1.5 s). Findings in
the library-mode concept, "Python on demand".
