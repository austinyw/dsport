---
type: task
title: 'Changing the disk space check should not ask for a full Stage A'
description: 'tools/diskspace.py never shapes a build''s output, but it counts as a Stage A input, so any edit to it costs a full rebuild of both games.'
status: draft
task_state: proposed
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
