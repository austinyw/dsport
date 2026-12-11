---
type: task
title: 'One install: one build command and a harness that picks the game, not the folder'
description: 'One build writes the combined game folder (shared override, data, music, one TLK, one cfg); harness.py --ds2 starts DS2 in that folder; both suites pass on it.'
status: draft
task_state: rejected
parent: game-select-one-install
priority: 6
size: M
depends_on: [/tasks/ds2-resref-namespace.md, /tasks/one-install-tlk-merge.md, /tasks/one-install-game-tables.md]
touches: [tools/build_game.py, tools/build_ds2.py, tools/paths.py, tools/harness.py, tools/buildstamp.py, tools/session.py]
tags: [build, ds2, testing]
generated:
  by: claude-code/claude-opus-5-5
  at: 2026-12-10T16:00:00Z
---

# One install: build and harness

Split from [game-select-one-install](/tasks/game-select-one-install.md) (step 6).

## Do
- One command builds DS1 and DS2 into one folder (today `OUT/ds1` and `OUT/ds2`, two cfgs, `gui` vs `gui-ds2` that differ only in `DSHarness.py`, separate cache and save folders; `tools/paths.py` `Layout`). `data/` and `music/` already have no shared names (2026-12-10 inventory: data 32 + 138, music 298 + 61); `sounds/` is 30 identical files.
- Stage stamps (`buildstamp.py`), main's background rebuild (`mainbuild.py`) and `session.py gate` follow the new layout.
- `harness.py --ds2` selects the game (the variable/PlayMode of [one-install-game-tables](/tasks/one-install-game-tables.md)) in the shared folder; `DSHarness.py` merges into one copy.
- `tools/oneinstall_inventory.py` stays useful as the clash check (e.g. a build-time assertion that no shared name differs).

## Done when
`harness.py --all` and `--all --ds2` pass against the one folder, and a scenario starts each game from it. Then [game-select-one-install](/tasks/game-select-one-install.md) is done and [game-select-menu](/tasks/game-select-menu.md) can start.
