---
type: task
title: 'Changing the disk space check should not ask for a full Stage A'
description: 'tools/diskspace.py never shapes a build''s output, but it counts as a Stage A input, so any edit to it costs a full rebuild of both games.'
status: draft
task_state: done
parent: build-disk-space-preflight
priority: 4
size: S
depends_on: []
touches: [tools/buildstamp.py]
verify_none: Build tooling only; buildstamp.py --selftest and --deps cover it.
tags: [workflow, automation]
generated:
  by: claude
  at: 2026-12-17T00:00:00Z
---

# Goal
`buildstamp.py --deps tools/diskspace.py` says `ds1 stage a, ds2 stage a`: one changed line there asks for `ab` of both
games (the DS2 Stage A took 76 min on 2026-12-17). Like `buildlock.py`, it does not shape the output: add it to
`buildstamp.NOT_BUILD`. Not done in build-disk-space-preflight because stamp-requests-toml held `tools/buildstamp.py`.
First check that `link_or_copy` (used by `merge_patches`) is fine to leave out of the stamps, or move it to `build_game.py`.

# Done when
`buildstamp.py --deps tools/diskspace.py` names no game, and `buildstamp.py --selftest` passes.

# Result
tools/diskspace.py is in buildstamp.NOT_BUILD, and build_modules / Stage A scoping no longer follow the imports of a NOT_BUILD file (diskspace's selftest imports build_ds2, which had made build_ds2.py and ds2music.py DS1 Stage B inputs: the 3 buildstamp selftest failures on main). link_or_copy stays in diskspace.py: a hard link and a copy give merged the same bytes, and moving it into build_game.py would itself force Stage A of both games. Proof: `buildstamp.py --deps tools/diskspace.py` says `no build input` (was `ds1 stage a, ds2 stage a`), `--deps tools/ds2music.py` says `ds2 stage a` (was `ds1 stage b, ds2 stage a`), `--selftest` OK (was 3 FAILED), and build_modules() lists the same 71 modules before and after.
