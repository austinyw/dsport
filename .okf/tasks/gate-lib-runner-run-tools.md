---
type: task
title: 'Finish gate: count tools/lib_ticks as a run tool, and key receipts on the tree''s own scope rules'
description: 'A change to the library runner (tools/lib_ticks.py, tools/lib_ticks/logic_runner.cpp) passes finish with no gate, though 18 "runner": "lib" scenarios run on it. Add it to buildstamp.RUN_TOOLS, and make receipt.key read RUN_TOOLS from the tree, as it does NOT_BUILD, so a branch that changes RUN_TOOLS can still finish.'
status: draft
task_state: done
parent: gemrb-live-mcp
priority: 3
size: S
verify_none: gate tooling only (receipt.py --selftest covers it); no game input or scenario changes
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

Second case (2026-12-12, [items3d-icons](/tasks/items3d-icons.md), refused twice, ~87 worker minutes): the branch
added `art/items3d/` to `buildstamp.INPUTS` and to the hard-coded prefixes in `receipt.in_scope`. Receipts keyed
`c42d9b05…` (branch scope), finish keyed the tip `89184343…` (main's scope). Unblocked by landing the scope lines on
main first (3dab69c8). So the bug is any scope rule read from the running code, not only `RUN_TOOLS`.

## Do
- Put every scope rule in `tools/buildstamp.py` constants (the top folders now hard-coded in `receipt.TOP` and
  `in_scope`'s `art/items3d/`, `INPUTS`, `RUN_TOOLS`, `NOT_BUILD`), and have `receipt.key` read all of them from
  `tree`'s own `tools/buildstamp.py` (generalise `_tree_not_build` to one AST read of named constants, the running
  code's values as fallback), passing them to `in_scope`.
- Add `'tools/lib_ticks'` to `buildstamp.RUN_TOOLS` (covers `lib_ticks.py` and `lib_ticks/`).
- `receipt.py --selftest`: cases where the branch adds a RUN_TOOLS prefix, and where it adds a top-level input folder
  (as `art/items3d`), and the receipt still matches at finish.
- This branch itself changes no run tool under main's rules at merge time (`buildstamp.py` is in `NOT_BUILD`,
  `receipt.py` is no run tool), so it needs no receipt; check that `finish` says so.

## Done when
`touched_inputs(['tools/lib_ticks/logic_runner.cpp'])` returns it; the receipt selftest covers a RUN_TOOLS change;
a later branch touching `tools/lib_ticks/` gets gated for DS1 and DS2 and finishes.

## Result
Done 2026-12-12. `buildstamp.RUN_TOOLS` gains `'tools/lib_ticks'`; scope rules live in `buildstamp.SCOPE_RULES` (`INPUTS`, new `SUITE_ONLY = ('tests',)`, `NOT_BUILD`, `RUN_TOOLS`; `in_top()` replaces the hard-coded `receipt.TOP` / `art/items3d/` and `touched_inputs`' literal). `receipt.tree_rules(tree)` reads them all in one AST pass of the tree's `buildstamp.py` (running values as fallback); `key()` uses them, and `touched_games` counts a path in scope under either side's rules (like the modules). Evidence: `receipt.py --selftest` OK, with new cases for a branch adding a RUN_TOOLS prefix and a top-level INPUTS folder (refused without a receipt, merges on its worktree receipt, a later edit makes it stale); `touched_inputs(['tools/lib_ticks/logic_runner.cpp', 'tools/lib_ticks.py'])` returns both; a throwaway commit editing `logic_runner.cpp` on this branch gives `touched_games` = ['ds1', 'ds2']. This branch itself needs no receipt (see the gate run below).
