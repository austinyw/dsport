---
type: task
title: 'Receipt key uses tree''s own buildstamp.NOT_BUILD'
description: 'receipt.key() hashed in-scope files using main''s buildstamp.NOT_BUILD instead of the checked tree''s own buildstamp.py, invalidating receipts made in older worktrees whenever main adds a path to NOT_BUILD.'
status: draft
task_state: done
priority: 5
size: S
parent: buildstamp-not-build-lib-ticks
depends_on: []
touches: [tools/receipt.py]
verify_none: "tools/receipt.py is not a build input or run tool; verified with receipt.py --selftest including the new tree NOT_BUILD test case"
tags: [process, harness]
generated:
  by: antigravity/gemini
  at: 2026-12-06T12:48:00Z
---

# Receipt key uses tree's own buildstamp.NOT_BUILD

**Opened (agent, 2026-12-06):** discovered immediately after merging [buildstamp-not-build-lib-ticks](/tasks/buildstamp-not-build-lib-ticks.md): adding `'tools/lib_ticks/'` to `buildstamp.NOT_BUILD` changed `receipt.key()` on `main` relative to existing worktrees that still had the previous `NOT_BUILD`, causing valid worktree receipts (such as `ds1-scroll-spells-spl`'s) to be rejected as stale.

## Result
- `tools/receipt.py`: `key()` now extracts `NOT_BUILD` from `tree`'s own `tools/buildstamp.py` (`_tree_not_build`) via AST, matching how `build_modules(tree=tree)` already scopes each tree by its own imports.
- Added a selftest case in `tools/receipt.py --selftest`; all checks pass.
