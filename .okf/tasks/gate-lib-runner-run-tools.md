---
type: task
title: 'Finish gate: count tools/lib_ticks as a run tool, and key receipts on the tree''s own RUN_TOOLS'
description: 'A change to the library runner (tools/lib_ticks.py, tools/lib_ticks/logic_runner.cpp) passes finish with no gate, though 18 "runner": "lib" scenarios run on it. Add it to buildstamp.RUN_TOOLS, and make receipt.key read RUN_TOOLS from the tree, as it does NOT_BUILD, so a branch that changes RUN_TOOLS can still finish.'
status: draft
task_state: open
parent: gemrb-live-mcp
priority: 3
size: S
touches: [tools/buildstamp.py, tools/receipt.py]
tags: [harness, testing, gate]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-12T14:30:00Z
---

# Finish gate: count tools/lib_ticks as a run tool

## Why
Found in [gemrb-live-mcp](/tasks/gemrb-live-mcp.md) (2026-12-12): `session.py gate` said "no game needs a receipt"
for a branch that changed only `tools/lib_ticks/logic_runner.cpp`. `buildstamp.RUN_TOOLS` lacks `tools/lib_ticks`, and
`buildstamp.NOT_BUILD` lists `tools/lib_ticks/`, so neither rule sees the runner that the `"runner": "lib"` scenarios
(11 DS1, 7 DS2 on that date) run on.

Adding it in that branch made finish impossible: `receipt.in_scope` reads `buildstamp.RUN_TOOLS` from the running
code. The gate ran the branch's code (lib_ticks in scope, key `70bcbdc9…`), and finish ran main's (out of scope, key
`77d9fc47…`), so the receipts were always stale. `_tree_not_build` already solves the same problem for `NOT_BUILD` by
reading it from the tree's own `tools/buildstamp.py`.

## Do
- `receipt.key`: read `RUN_TOOLS` from `tree`'s `tools/buildstamp.py` (an `_tree_run_tools` beside `_tree_not_build`,
  same AST read, the running code's value as fallback), and pass it to `in_scope`.
- Add `'tools/lib_ticks'` to `buildstamp.RUN_TOOLS` (covers `lib_ticks.py` and `lib_ticks/`).
- `receipt.py --selftest`: a case where the branch adds a RUN_TOOLS prefix and the receipt still matches at finish.
- This branch itself changes no run tool under main's rules at merge time (`buildstamp.py` is in `NOT_BUILD`,
  `receipt.py` is no run tool), so it needs no receipt; check that `finish` says so.

## Done when
`touched_inputs(['tools/lib_ticks/logic_runner.cpp'])` returns it; the receipt selftest covers a RUN_TOOLS change;
a later branch touching `tools/lib_ticks/` gets gated for DS1 and DS2 and finishes.
