---
type: task
title: 'buildstamp: walk build modules with the keyed tree''s NOT_BUILD'
description: 'receipt.key takes its scope rules from the keyed tree, but buildstamp.game_modules/build_modules walk imports (function-level ones too) with the running code''s NOT_BUILD. A branch that adds a module to NOT_BUILD and imports tools modules from it gets every receipt called stale by main''s finish.'
status: draft
task_state: proposed
parent: worktree-partial-stage-a
priority: 3
size: S
depends_on: []
touches: [tools/buildstamp.py, tools/receipt.py]
tags: [workflow, gate]
verify_none: Gate tooling; proof is a receipt.py / buildstamp.py --selftest case where a tree adds a NOT_BUILD module that imports a tools module.
---

# buildstamp: walk build modules with the keyed tree's NOT_BUILD

## Why
worktree-partial-stage-a was refused at finish twice (refusals 3 and 4, 2026-12-18), and the cause was deterministic. The branch adds `tools/partialstage.py` to `NOT_BUILD`, and `partialstage.task_scenarios` ran `import receipt` inside a function. Main's `buildstamp.game_modules(tree=<branch>)` still walks partialstage.py, because main's `NOT_BUILD` lacks it, and follows that import. That adds 13 modules (session.py, receipt.py, kb.py, ...) to ds1/ds2: 82/88 modules against the branch's 69/75. So main's `receipt.key(<branch>, game='ds1')` was `0fece0fc...` where the worktree's was `f092d4d6...`, and every gate rerun was stale at finish. The branch worked around it with `importlib.import_module` (see the pitfall "Suite gate: a branch that adds a new tools/*.py module").

## Approach (suggested)
Have `game_modules` / `build_modules(tree=...)` take the tree's `NOT_BUILD` (`receipt.tree_rules(tree, cwd)` or a shared reader in buildstamp) and stop the walk at those paths, so finish and the worktree scope the same modules whatever the running code's rules are.

## Done when
A selftest builds a tree that adds a `NOT_BUILD` module which imports a tools module. Main's `key()` of that tree then equals the tree's own `key()`. The pitfall's "one gap is left" sentence is updated to say the gap is fixed.
