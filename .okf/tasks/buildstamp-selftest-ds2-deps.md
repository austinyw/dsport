---
type: task
title: 'buildstamp selftest: build_ds2.py and ds2music.py count as DS1 Stage B inputs'
description: 'buildstamp.py --selftest fails 3 checks on main: dependencies(tools/build_ds2.py) and (tools/ds2music.py) give ds1 b, want only ds2 a.'
status: draft
task_state: proposed
parent: worktree-lazy-seeding
priority: 3
size: S
depends_on: []
touches: [tools/buildstamp.py, tools/diskspace.py]
verify_none: build-input map tooling; proved by buildstamp.py --selftest
tags: [workflow, build]
---

`tools/buildstamp.py --selftest` prints `3 FAILED` on main (3322cb1c, 2026-12-17): `dependencies(tools/build_ds2.py)` and `dependencies(tools/ds2music.py)` return `{'ds1': 'b', 'ds2': 'a'}` (want `{'ds2': 'a'}`), and `changed(tools/ds2music.py, ds1, None)` lists the file.

**Why:** a DS2-only change then asks for a DS1 rebuild and a DS1 gate receipt, which costs every DS2 task a DS1 build and suite run.

Likely cause (unchecked): `tools/diskspace.py:181` imports `build_ds2` inside a function, and `build_game.py` imports `diskspace` (build-disk-space-preflight, 62cd590e), so the import walk in `build_modules` reaches build_ds2 from the DS1 entry. Either import it lazily by name, or have the walk skip that edge, then make the selftest pass.
