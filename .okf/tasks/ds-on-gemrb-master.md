---
type: task
title: 'Dark Sun crashes on a GemRB master build'
description: 'On a build of upstream master (1900789bd) the port crashes with an access violation right after "[Actor]: Examining classes.2da" in SetupGame; it runs on 0.9.5. Find the cause, so the port survives the next GemRB release and upstream fixes can be tested in-game.'
status: draft
task_state: open
priority: 5
size: M
depends_on: [/tasks/gemrb-source-build.md]
touches: [gemrb/override, gemrb/GUIScripts, tools/build_game.py]
tags: [gemrb, upstream, compatibility]
generated:
  by: claude-code/claude-fable-5-2
  at: 2026-12-01T22:10:00Z
---

# Dark Sun crashes on a GemRB master build

## Goal
We know why the port does not start on GemRB master and what it takes to run on it (a fix on our side, or an upstream bug report).

## Context
- Seen 2026-12-01 ([upstream-fullscreen-window-size](/tasks/upstream-fullscreen-window-size.md)): scenario `fullscreen_toggle` with `DS_GEMRB=D:\Downloads\gemrb\gemrb-build\pr-upstream-fullscreen-window-size-install` (master 1900789bd plus a 15-line SDLVideo change) and the cfgs written for that install ends after 2 s with exit code 3221225477 (0xC0000005). The last log lines: `Loading Script SetupGame`, `Found 'protagon.cre'`, `Found 'clskills.2da'`, `Couldn't find 'damage.2da'`, `'overlay.2da'`, `'qslots.2da'`, `Found 'xpcap.2da'`, `Found 'classes.2da'`, `[Actor]: Examining classes.2da`. Earlier in the log master also misses `months.2da`, `restmov.2da`, `npclevel.2da`.
- The same game build runs on 0.9.5 (`ship-install`, `test-fullscreen-window-size-install`).
- No crash dump was written for the run on the harness's hidden desktop. Run it with `--foreground` and read the dump as in [Building GemRB from source](/reference/gemrb-source-build.md) ("Reading a crash dump"): the master installs have `.pdb` files.
- Likely area: `Actor.cpp`'s class table setup (`InitActorTables`) reads more columns or tables on master than our `classes.2da` and friends provide.
- Setting `DS_GEMRB` for the harness alone is not enough: the cfgs in `build/` keep the old `GemRBPath`/`PluginsPath` (run `build_game.write_cfgs()` with it set, see the same reference).
- Until this is done, upstream PRs are checked in-game with GemRB's demo game ([GemRB upstream MR conventions](/reference/gemrb-upstream-mrs.md)).

## Done when
The cause is written into [GemRB reference](/reference/gemrb-reference.md), and either a scenario passes on a master build or the remaining work is filed as tasks.
